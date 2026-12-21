"""Strict Pydantic v2 schemas for SolarSaathi 2.0 REST API."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ExplanationLayer(BaseModel):
    what_recommended: str
    why_recommended: str
    inputs_used: dict[str, Any]
    assumptions: list[str]
    limitations: list[str]


class AdvisorRequest(BaseModel):
    monthly_consumption_kwh: float = Field(..., gt=0, le=20000)
    tariff_mode: Literal["oerc_slabs", "flat"] = "oerc_slabs"
    tariff_inr_per_kwh: float = Field(default=6.0, ge=0, le=30)
    location_circle: str = Field(default="Bhubaneswar (Circle I)", min_length=1, max_length=100)
    consumer_category: Literal["Residential", "Commercial / Other"] = "Residential"
    rooftop_area_sqft: float = Field(default=400.0, gt=0, le=50000)
    capacity_kw: float = Field(default=3.0, gt=0, le=100)
    specific_yield_kwh_per_kw_month: float = Field(default=120.0, gt=20, le=250)
    system_cost_inr_per_kw: float = Field(default=60000.0, gt=10000, le=250000)
    export_tariff_inr_per_kwh: float = Field(default=0.0, ge=0, le=20)
    degradation_pct_per_year: float = Field(default=0.5, ge=0, le=3.0)
    tariff_escalation_pct_per_year: float = Field(default=0.0, ge=0, le=12.0)
    loan_interest_pct: float = Field(default=7.0, ge=0, le=25.0)
    loan_tenure_years: int = Field(default=5, ge=1, le=15)
    sanctioned_load_kw: float | None = Field(default=None, gt=0, le=100)
    as_of_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class SinglePredictRequest(BaseModel):
    circle: str = "Electrical Circle - I ,Bhubaneswar"
    division: str = "DEMO_DIV"
    volt_lvl: float = Field(default=0.23, gt=0)
    ucrate_cat: str = "DOM_OTH"
    phase_supply_type: str = "1Ph"
    bill_load: float = Field(default=2.0, gt=0, le=500)
    sanc_load: float = Field(default=3.0, gt=0, le=500)
    sol_inst_pack: float = Field(default=3.0, ge=0, le=500)
    pstng_date_new: str = Field(default="2026-07-15")
    net_sol_met_date: str = Field(default="2026-05-08")
    gen_sol_met_date: str = Field(default="2026-05-08")
    mru_type: Literal["LTSOL", "0SPP", "NSBM", "REGULAR"] = "LTSOL"
    tot_imp_units_kwh: float = Field(default=250.0, ge=0, le=100000)
    tot_imp_units_kvh: float = Field(default=0.0, ge=0, le=100000)
    tot_exp_units_kwh: float = Field(default=140.0, ge=0, le=100000)
    tot_exp_units_kvh: float = Field(default=0.0, ge=0, le=100000)


class CopilotChatRequest(BaseModel):
    session_id: str = Field(default="default", min_length=1, max_length=64)
    question: str = Field(..., min_length=1, max_length=1200)
    advisor_result: dict[str, Any] | None = None
    lang: Literal["en", "hi", "or"] = "en"


class SimulatorRequest(BaseModel):
    monthly_consumptions_kwh: list[float] = Field(default=[200.0, 300.0, 450.0], min_length=1, max_length=6)
    capacities_kw: list[float] = Field(default=[1.0, 2.0, 3.0, 4.0, 5.0], min_length=1, max_length=8)
    tariff_mode: Literal["oerc_slabs", "flat"] = "oerc_slabs"
    tariff_inr_per_kwh: float = Field(default=6.0, ge=0, le=30)
    specific_yield_kwh_per_kw_month: float = Field(default=120.0, gt=20, le=250)
    system_cost_inr_per_kw: float = Field(default=60000.0, gt=10000, le=250000)
    consumer_category: Literal["Residential", "Commercial / Other"] = "Residential"


class SensitivityRequest(BaseModel):
    monthly_consumption_kwh: float = Field(default=300.0, gt=0, le=20000)
    capacity_kw: float = Field(default=3.0, gt=0, le=100)
    tariff_mode: Literal["oerc_slabs", "flat"] = "oerc_slabs"
    tariff_inr_per_kwh: float = Field(default=6.0, ge=0, le=30)
    specific_yield_kwh_per_kw_month: float = Field(default=120.0, gt=20, le=250)
    system_cost_inr_per_kw: float = Field(default=60000.0, gt=10000, le=250000)
    consumer_category: Literal["Residential", "Commercial / Other"] = "Residential"


class ScenarioSaveRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    payload: dict[str, Any]
    result: dict[str, Any]


class AssessmentSaveRequest(BaseModel):
    label: str = Field(default="My Household Assessment", min_length=1, max_length=100)
    payload: AdvisorRequest


class CopilotRenameRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=80)


class CopilotFeedbackRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=64)
    message_index: int = Field(..., ge=0)
    rating: Literal["up", "down"]
    note: str = Field(default="", max_length=400)


class AdoptionSaveRequest(BaseModel):
    stages: list[dict[str, Any]]
    assessment: dict[str, Any] | None = None


class PolicyCreateRequest(BaseModel):
    policy_key: str = Field(..., min_length=2, max_length=64)
    title: str = Field(..., min_length=3, max_length=160)
    category: str = Field(..., min_length=2, max_length=60)
    publisher: str = Field(..., min_length=2, max_length=120)
    source_url: str = Field(..., min_length=8, max_length=300)
    region: str = Field(default="Odisha", max_length=80)
    consumer_category: str = Field(default="Residential", max_length=60)
    value: dict[str, Any]
    units: str = Field(default="", max_length=40)
    effective_from: str = Field(..., min_length=8, max_length=20)
    effective_until: str | None = None
    publication_date: str | None = None
    last_verified: str | None = None
    status: Literal["draft", "under_review", "verified", "published", "expired", "archived"] = "draft"
    doc_ref: str | None = None
    verification_status: Literal[
        "directly_verified",
        "verified_official_page",
        "portal_reference_only",
        "pending_official_order",
    ] | None = None
    page_ref: str | None = Field(default=None, max_length=400)


class PolicyTransitionRequest(BaseModel):
    status: Literal["draft", "under_review", "verified", "published", "expired", "archived"]
    note: str = Field(default="", max_length=300)


class KnowledgeSubmitRequest(BaseModel):
    title: str = Field(..., min_length=4, max_length=160)
    category: str = Field(..., min_length=2, max_length=60)
    summary: str = Field(..., min_length=10, max_length=800)
    source_url: str = Field(..., min_length=8, max_length=300)
    publisher: str = Field(..., min_length=2, max_length=120)


class KnowledgeReviewRequest(BaseModel):
    status: Literal["approved", "rejected"]


class ReportGenerateRequest(BaseModel):
    report_type: Literal["household", "readiness", "scenario", "model", "discom", "prediction"]
    title: str = Field(default="", max_length=140)
    advisor_payload: AdvisorRequest | None = None
    prediction_payload: SinglePredictRequest | None = None
    scenario_payload: dict[str, Any] | None = None
    circles: list[str] | None = None
    sections: list[str] | None = None
