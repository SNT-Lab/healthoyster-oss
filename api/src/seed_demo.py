"""Demo seed script — initialises schema and populates realistic demo data.

Run as a one-off Cloud Run Job:
  python -m src.seed_demo
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import random
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/healthoyster",
)

# ---------------------------------------------------------------------------
# Agent definitions (all 23 agents)
# ---------------------------------------------------------------------------

AGENTS = [
    {
        "name": "scheduling",
        "description": "Manages patient appointment scheduling for all imaging modalities (CT, MRI, X-Ray, Ultrasound, PET). Checks slot availability, applies modality-specific prep time rules, and confirms bookings.",
        "version": "1.0.0",
        "agent_card": {
            "name": "scheduling",
            "description": "Scheduling agent for imaging modalities.",
            "version": "1.0.0",
            "skills": [
                {"name": "check_availability", "tags": ["scheduling"]},
                {"name": "book_appointment", "tags": ["scheduling"]},
                {"name": "send_confirmation", "tags": ["scheduling"]},
            ],
            "tags": ["scheduling", "operations"],
        },
    },
    {
        "name": "patient_prep",
        "description": "Prepares patients for imaging procedures by generating modality-specific preparation instructions, reviewing contraindications, and confirming readiness.",
        "version": "1.0.0",
        "agent_card": {
            "name": "patient_prep",
            "description": "Patient preparation agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "generate_prep_instructions", "tags": ["patient"]},
                {"name": "check_contraindications", "tags": ["patient", "safety"]},
            ],
            "tags": ["patient", "preparation"],
        },
    },
    {
        "name": "insurance_auth",
        "description": "Verifies patient insurance eligibility and manages prior authorization for imaging procedures. Checks coverage, submits auth requests, and tracks approval status.",
        "version": "1.0.0",
        "agent_card": {
            "name": "insurance_auth",
            "description": "Insurance eligibility and prior auth agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "verify_eligibility", "tags": ["insurance"]},
                {"name": "submit_prior_auth", "tags": ["insurance", "auth"]},
                {"name": "check_auth_status", "tags": ["insurance"]},
            ],
            "tags": ["insurance", "authorization"],
        },
    },
    {
        "name": "imaging_order",
        "description": "Receives and processes radiology orders for CT, MRI, X-Ray, Ultrasound, PET, and Mammography. Validates clinical indications against ACR appropriateness criteria.",
        "version": "1.0.0",
        "agent_card": {
            "name": "imaging_order",
            "description": "Radiology order validation and processing agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "validate_order", "tags": ["order"]},
                {"name": "check_acr_criteria", "tags": ["order", "clinical"]},
                {"name": "route_to_modality", "tags": ["order"]},
            ],
            "tags": ["orders", "radiology"],
        },
    },
    {
        "name": "image_qa",
        "description": "Performs pre-reading image quality assessment: evaluates imaging technique (kV, mAs, contrast timing), detects motion artefacts, and flags studies needing repeat acquisition.",
        "version": "1.0.0",
        "agent_card": {
            "name": "image_qa",
            "description": "Image quality assessment agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "assess_image_quality", "tags": ["qa", "imaging"]},
                {"name": "detect_artifacts", "tags": ["qa"]},
                {"name": "flag_repeat", "tags": ["qa", "workflow"]},
            ],
            "tags": ["quality", "imaging"],
        },
    },
    {
        "name": "worklist_manager",
        "description": "Manages the DICOM reading worklist: retrieves pending studies from PACS, checks queue depth by modality, and assigns priority based on clinical urgency.",
        "version": "1.0.0",
        "agent_card": {
            "name": "worklist_manager",
            "description": "DICOM worklist management agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "get_worklist", "tags": ["worklist", "pacs"]},
                {"name": "assign_priority", "tags": ["worklist"]},
                {"name": "route_to_radiologist", "tags": ["worklist"]},
            ],
            "tags": ["worklist", "operations"],
        },
    },
    {
        "name": "ai_detection",
        "description": "Runs AI-assisted Computer-Aided Detection (CAD) on imaging studies using modality-specific deep learning models. Flags candidate findings for radiologist review.",
        "version": "1.0.0",
        "agent_card": {
            "name": "ai_detection",
            "description": "AI-assisted detection and CAD agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "run_cad_model", "tags": ["ai", "detection"]},
                {"name": "flag_findings", "tags": ["ai", "findings"]},
                {"name": "generate_heatmap", "tags": ["ai", "visualization"]},
            ],
            "tags": ["ai", "detection", "cad"],
        },
    },
    {
        "name": "radiology_report",
        "description": "Generates structured radiology reports for CT, MRI, X-Ray, Ultrasound, PET, and Mammography studies following ACR reporting standards.",
        "version": "1.0.0",
        "agent_card": {
            "name": "radiology_report",
            "description": "Structured radiology report generation agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "generate_report", "tags": ["report", "radiology"]},
                {"name": "apply_acr_template", "tags": ["report"]},
                {"name": "include_measurements", "tags": ["report", "measurements"]},
            ],
            "tags": ["reporting", "radiology"],
        },
    },
    {
        "name": "report_dictation",
        "description": "Handles radiology report dictation workflow: normalises and cleans raw dictation text, expands abbreviations, and structures into ACR-compliant sections.",
        "version": "1.0.0",
        "agent_card": {
            "name": "report_dictation",
            "description": "Report dictation normalisation agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "normalise_dictation", "tags": ["dictation"]},
                {"name": "expand_abbreviations", "tags": ["dictation", "nlp"]},
                {"name": "structure_sections", "tags": ["dictation", "report"]},
            ],
            "tags": ["dictation", "reporting"],
        },
    },
    {
        "name": "report_signoff",
        "description": "Handles the final radiologist sign-off workflow: completeness review, optional amendment application, and cryptographic attestation before distribution.",
        "version": "1.0.0",
        "agent_card": {
            "name": "report_signoff",
            "description": "Radiologist sign-off and attestation agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "review_completeness", "tags": ["signoff", "qa"]},
                {"name": "apply_amendment", "tags": ["signoff"]},
                {"name": "attest_report", "tags": ["signoff", "compliance"]},
            ],
            "tags": ["signoff", "compliance"],
        },
    },
    {
        "name": "report_distribution",
        "description": "Packages, escalates, and delivers signed radiology reports to all relevant recipients. Checks impression for critical findings and triggers immediate escalation if needed.",
        "version": "1.0.0",
        "agent_card": {
            "name": "report_distribution",
            "description": "Report delivery and escalation agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "deliver_report", "tags": ["distribution"]},
                {"name": "escalate_critical", "tags": ["distribution", "critical"]},
                {"name": "notify_referrer", "tags": ["distribution"]},
            ],
            "tags": ["distribution", "reporting"],
        },
    },
    {
        "name": "billing_coding",
        "description": "Assigns CPT procedure codes and ICD-10 diagnosis codes for radiology studies, validates code pairs for payer compliance, and calculates expected reimbursement.",
        "version": "1.0.0",
        "agent_card": {
            "name": "billing_coding",
            "description": "Radiology billing and coding agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "assign_cpt_codes", "tags": ["billing", "coding"]},
                {"name": "assign_icd10_codes", "tags": ["billing", "coding"]},
                {"name": "validate_code_pairs", "tags": ["billing", "compliance"]},
            ],
            "tags": ["billing", "coding"],
        },
    },
    {
        "name": "claims_processor",
        "description": "Manages the full insurance claim lifecycle for radiology procedures: builds ANSI X12 837P professional claims, submits to clearinghouse, and tracks remittance.",
        "version": "1.0.0",
        "agent_card": {
            "name": "claims_processor",
            "description": "Insurance claims lifecycle agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "build_837p_claim", "tags": ["claims", "billing"]},
                {"name": "submit_to_clearinghouse", "tags": ["claims"]},
                {"name": "track_remittance", "tags": ["claims", "payment"]},
            ],
            "tags": ["claims", "billing"],
        },
    },
    {
        "name": "triage",
        "description": "Clinical triage agent that assesses patient symptoms, checks urgency level, and routes to appropriate care pathway.",
        "version": "1.0.0",
        "agent_card": {
            "name": "triage",
            "description": "Clinical triage and routing agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "assess_urgency", "tags": ["triage", "clinical"]},
                {"name": "route_care_pathway", "tags": ["triage"]},
            ],
            "tags": ["triage", "clinical"],
        },
    },
    {
        "name": "patient_history",
        "description": "Retrieves full diagnostic context for a patient: prior imaging studies from the archive, recent lab results, current medication list, and documented allergies.",
        "version": "1.0.0",
        "agent_card": {
            "name": "patient_history",
            "description": "Patient history and context retrieval agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "retrieve_prior_studies", "tags": ["history", "pacs"]},
                {"name": "retrieve_lab_results", "tags": ["history", "labs"]},
                {"name": "retrieve_medications", "tags": ["history", "meds"]},
            ],
            "tags": ["history", "patient"],
        },
    },
    {
        "name": "ehr_checker",
        "description": "Checks the electronic health record of a patient and records this in a standardised format readable for other agents.",
        "version": "1.0.0",
        "agent_card": {
            "name": "ehr_checker",
            "description": "EHR data standardisation agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "fetch_ehr_record", "tags": ["ehr"]},
                {"name": "standardise_ehr_data", "tags": ["ehr", "data"]},
            ],
            "tags": ["ehr", "clinical"],
        },
    },
    {
        "name": "prior_comparison",
        "description": "Performs interval change analysis by loading prior radiology reports, comparing current measurements against baselines, and generating structured change summaries.",
        "version": "1.0.0",
        "agent_card": {
            "name": "prior_comparison",
            "description": "Prior study comparison and interval analysis agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "load_prior_report", "tags": ["comparison", "pacs"]},
                {"name": "compare_measurements", "tags": ["comparison", "measurements"]},
                {"name": "summarise_interval_change", "tags": ["comparison", "report"]},
            ],
            "tags": ["comparison", "radiology"],
        },
    },
    {
        "name": "lesion_measurement",
        "description": "Performs precise radiological measurements of lesions and structures: bi-dimensional and volumetric measurements using RECIST 1.1 criteria.",
        "version": "1.0.0",
        "agent_card": {
            "name": "lesion_measurement",
            "description": "Lesion measurement and RECIST assessment agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "measure_lesion", "tags": ["measurement", "recist"]},
                {"name": "characterise_lesion", "tags": ["measurement"]},
                {"name": "apply_recist_criteria", "tags": ["measurement", "oncology"]},
            ],
            "tags": ["measurement", "oncology"],
        },
    },
    {
        "name": "differential_dx",
        "description": "Generates radiologically-driven differential diagnoses ranked by likelihood. Incorporates modality-specific findings, clinical context, and imaging patterns.",
        "version": "1.0.0",
        "agent_card": {
            "name": "differential_dx",
            "description": "Differential diagnosis generation agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "generate_differentials", "tags": ["diagnosis", "clinical"]},
                {"name": "rank_by_likelihood", "tags": ["diagnosis"]},
                {"name": "suggest_workup", "tags": ["diagnosis", "clinical"]},
            ],
            "tags": ["diagnosis", "clinical"],
        },
    },
    {
        "name": "critical_results",
        "description": "Detects critical and urgent imaging findings (intracranial haemorrhage, aortic dissection, pulmonary embolism) and triggers immediate radiologist and clinician notification.",
        "version": "1.0.0",
        "agent_card": {
            "name": "critical_results",
            "description": "Critical finding detection and escalation agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "detect_critical_finding", "tags": ["critical", "safety"]},
                {"name": "notify_radiologist", "tags": ["critical", "escalation"]},
                {"name": "notify_clinician", "tags": ["critical", "escalation"]},
            ],
            "tags": ["critical", "safety", "escalation"],
        },
    },
    {
        "name": "note_prep",
        "description": "Clinical note preparation agent that drafts structured clinical notes and looks up relevant ICD-10 codes for documentation.",
        "version": "1.0.0",
        "agent_card": {
            "name": "note_prep",
            "description": "Clinical note drafting agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "draft_clinical_note", "tags": ["notes", "clinical"]},
                {"name": "lookup_icd10", "tags": ["notes", "coding"]},
            ],
            "tags": ["notes", "clinical"],
        },
    },
    {
        "name": "quality_review",
        "description": "Performs radiology quality assurance: checks report completeness against modality-specific section requirements, flags missing findings, and scores report quality.",
        "version": "1.0.0",
        "agent_card": {
            "name": "quality_review",
            "description": "Radiology QA and report completeness agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "check_completeness", "tags": ["qa", "report"]},
                {"name": "score_report_quality", "tags": ["qa"]},
                {"name": "flag_missing_sections", "tags": ["qa", "report"]},
            ],
            "tags": ["qa", "radiology"],
        },
    },
    {
        "name": "patient_followup",
        "description": "Closes the imaging care loop by communicating results to patients via portal or email, scheduling follow-up appointments, and tracking action item completion.",
        "version": "1.0.0",
        "agent_card": {
            "name": "patient_followup",
            "description": "Patient result communication and follow-up agent.",
            "version": "1.0.0",
            "skills": [
                {"name": "send_result_to_patient", "tags": ["followup", "communication"]},
                {"name": "schedule_followup", "tags": ["followup", "scheduling"]},
                {"name": "track_action_items", "tags": ["followup"]},
            ],
            "tags": ["followup", "patient"],
        },
    },
]

# ---------------------------------------------------------------------------
# Pipeline definitions
# ---------------------------------------------------------------------------


def _step(sid, agent, label, x, y):
    return {"id": sid, "agent_name": agent, "label": label, "position_x": x, "position_y": y}


def _edge(eid, src, tgt):
    return {"id": eid, "source_step_id": src, "target_step_id": tgt}


IMAGING_OPS_STEPS = [
    _step("s1", "scheduling", "Patient Scheduling", 100, 100),
    _step("s2", "patient_prep", "Patient Preparation", 300, 100),
    _step("s3", "insurance_auth", "Insurance Authorization", 500, 100),
    _step("s4", "imaging_order", "Order Processing", 700, 100),
    _step("s5", "image_qa", "Image QA", 900, 100),
    _step("s6", "worklist_manager", "Worklist Management", 1100, 100),
    _step("s7", "ai_detection", "AI Detection", 1300, 100),
    _step("s8", "radiology_report", "Report Generation", 1500, 100),
    _step("s9", "report_dictation", "Dictation", 1700, 100),
    _step("s10", "report_signoff", "Radiologist Sign-off", 1900, 100),
    _step("s11", "report_distribution", "Report Distribution", 2100, 100),
    _step("s12", "billing_coding", "Billing & Coding", 2300, 100),
    _step("s13", "claims_processor", "Claims Processing", 2500, 100),
]
IMAGING_OPS_EDGES = [_edge(f"e{i}", f"s{i}", f"s{i + 1}") for i in range(1, 13)]

DIAGNOSTICS_STEPS = [
    _step("d1", "triage", "Clinical Triage", 100, 100),
    _step("d2", "patient_history", "Patient History", 300, 100),
    _step("d3", "ehr_checker", "EHR Check", 500, 100),
    _step("d4", "prior_comparison", "Prior Study Comparison", 700, 100),
    _step("d5", "lesion_measurement", "Lesion Measurement", 900, 100),
    _step("d6", "differential_dx", "Differential Diagnosis", 1100, 100),
    _step("d7", "critical_results", "Critical Results", 1300, 100),
    _step("d8", "note_prep", "Clinical Note Prep", 1500, 100),
    _step("d9", "quality_review", "Quality Review", 1700, 100),
    _step("d10", "patient_followup", "Patient Follow-up", 1900, 100),
]
DIAGNOSTICS_EDGES = [_edge(f"f{i}", f"d{i}", f"d{i + 1}") for i in range(1, 10)]

PIPELINES = [
    {
        "name": "Medical Imaging Center — End-to-End Operations",
        "description": "Full operational workflow from patient scheduling through claims submission. Covers intake, prep, authorization, acquisition, AI-assisted reading, reporting, sign-off, distribution, and billing.",
        "steps": IMAGING_OPS_STEPS,
        "edges": IMAGING_OPS_EDGES,
    },
    {
        "name": "Diagnostics Support",
        "description": "Clinical diagnostics support pipeline. Triages the patient, retrieves history and EHR context, performs interval comparison and lesion measurement, generates differential diagnoses, escalates critical findings, and closes the loop with the patient.",
        "steps": DIAGNOSTICS_STEPS,
        "edges": DIAGNOSTICS_EDGES,
    },
]

# ---------------------------------------------------------------------------
# Task sample data
# ---------------------------------------------------------------------------

IMAGING_AGENTS = [
    "scheduling",
    "patient_prep",
    "insurance_auth",
    "imaging_order",
    "image_qa",
    "worklist_manager",
    "ai_detection",
    "radiology_report",
    "report_dictation",
    "report_signoff",
    "report_distribution",
    "billing_coding",
    "claims_processor",
]
DIAGNOSTICS_AGENTS = [
    "triage",
    "patient_history",
    "ehr_checker",
    "prior_comparison",
    "lesion_measurement",
    "differential_dx",
    "critical_results",
    "note_prep",
    "quality_review",
    "patient_followup",
]

STUDY_IDS = [f"ST-{random.randint(10000, 99999)}" for _ in range(30)]
PATIENT_IDS = [f"PT-{random.randint(1000, 9999)}" for _ in range(15)]
MODALITIES = ["CT", "MRI", "X-RAY", "ULTRASOUND", "PET"]
STATUSES = ["completed"] * 8 + ["failed"] * 1 + ["compliance_blocked"] * 1

TASK_TEMPLATES = [
    lambda sid, pid, mod: (
        f"Process {mod} study for patient {pid} | study: {sid}",
        "imaging_order",
    ),
    lambda sid, pid, mod: (f"Quality check {mod} images for study {sid}", "image_qa"),
    lambda sid, pid, mod: (f"Generate radiology report for {mod} study {sid}", "radiology_report"),
    lambda sid, pid, mod: (f"AI detection pass on {mod} study {sid}", "ai_detection"),
    lambda sid, pid, mod: (f"Schedule {mod} appointment for patient {pid}", "scheduling"),
    lambda sid, pid, mod: (f"Verify insurance eligibility for patient {pid}", "insurance_auth"),
    lambda sid, pid, mod: (f"Measure lesion in {mod} study {sid}", "lesion_measurement"),
    lambda sid, pid, mod: (f"Differential diagnosis for study {sid} findings", "differential_dx"),
    lambda sid, pid, mod: (f"Critical results check for {mod} study {sid}", "critical_results"),
    lambda sid, pid, mod: (f"Sign off report for study {sid}", "report_signoff"),
    lambda sid, pid, mod: (f"Distribute signed report for study {sid}", "report_distribution"),
    lambda sid, pid, mod: (f"CPT/ICD-10 coding for study {sid}", "billing_coding"),
    lambda sid, pid, mod: (f"Submit claim for study {sid} patient {pid}", "claims_processor"),
    lambda sid, pid, mod: (f"Triage patient {pid} — presenting symptoms", "triage"),
    lambda sid, pid, mod: (f"Retrieve history for patient {pid}", "patient_history"),
    lambda sid, pid, mod: (f"EHR check for patient {pid}", "ehr_checker"),
    lambda sid, pid, mod: (f"Prior comparison for {mod} study {sid}", "prior_comparison"),
    lambda sid, pid, mod: (f"Patient follow-up after study {sid}", "patient_followup"),
    lambda sid, pid, mod: (f"QA review of report for study {sid}", "quality_review"),
    lambda sid, pid, mod: (f"Dictation cleanup for study {sid} report", "report_dictation"),
]

# ---------------------------------------------------------------------------
# Audit log sample data
# ---------------------------------------------------------------------------

AUDIT_ACTIONS = [
    "task_received",
    "compliance_check",
    "agent_invoked",
    "agent_response",
    "audit_signed",
    "policy_evaluated",
    "report_generated",
    "critical_finding_escalated",
    "task_completed",
    "compliance_blocked",
    "report_signed_off",
    "claim_submitted",
]
VERDICTS = ["approved"] * 7 + ["blocked"] * 1 + ["escalated"] * 2


def _fake_signature():
    return secrets.token_hex(32)


def _fake_hash(content: str):
    return hashlib.sha256(content.encode()).hexdigest()


# ---------------------------------------------------------------------------
# Main seed logic
# ---------------------------------------------------------------------------


async def seed(
    session: AsyncSession, imaging_pipeline_id: uuid.UUID, diagnostics_pipeline_id: uuid.UUID
):
    from .models.agent_config import AgentConfig
    from .models.audit_log import AuditLog
    from .models.pipeline import Pipeline
    from .models.task_record import TaskRecord

    now = datetime.now(timezone.utc)

    # --- Agents ---
    log.info("Seeding %d agents...", len(AGENTS))
    for ag in AGENTS:
        existing = await session.execute(
            __import__("sqlalchemy", fromlist=["select"])
            .select(AgentConfig)
            .where(AgentConfig.name == ag["name"])
        )
        if existing.scalar_one_or_none():
            log.info("  skip (exists): %s", ag["name"])
            continue
        session.add(
            AgentConfig(
                name=ag["name"],
                description=ag["description"],
                version=ag["version"],
                agent_card=ag["agent_card"],
                policy={
                    "sandbox": {
                        "memory_mb": 512,
                        "cpu_limit": 0.5,
                        "read_only_fs": True,
                        "no_new_privileges": True,
                    }
                },
                is_active=True,
                last_heartbeat=now - timedelta(minutes=random.randint(1, 10)),
            )
        )
    await session.flush()
    log.info("Agents done.")

    # --- Pipelines ---
    log.info("Seeding pipelines...")
    for pl_data, pl_id in [
        (PIPELINES[0], imaging_pipeline_id),
        (PIPELINES[1], diagnostics_pipeline_id),
    ]:
        from sqlalchemy import select as sa_select

        existing = await session.execute(
            sa_select(Pipeline).where(Pipeline.name == pl_data["name"])
        )
        if existing.scalar_one_or_none():
            log.info("  skip (exists): %s", pl_data["name"])
            continue
        pl = Pipeline(
            id=pl_id,
            name=pl_data["name"],
            description=pl_data["description"],
            steps=pl_data["steps"],
            edges=pl_data["edges"],
        )
        session.add(pl)
    await session.flush()
    log.info("Pipelines done.")

    # --- Tasks (40 records spread over the past 7 days) ---
    log.info("Seeding task records...")
    pipeline_cycle = [imaging_pipeline_id, diagnostics_pipeline_id, None, None]
    pipeline_names = {
        imaging_pipeline_id: "Medical Imaging Center — End-to-End Operations",
        diagnostics_pipeline_id: "Diagnostics Support",
        None: None,
    }
    for i in range(40):
        tmpl = TASK_TEMPLATES[i % len(TASK_TEMPLATES)]
        sid = random.choice(STUDY_IDS)
        pid = random.choice(PATIENT_IDS)
        mod = random.choice(MODALITIES)
        summary, agent_name = tmpl(sid, pid, mod)
        minutes_ago = random.randint(5, 60 * 24 * 7)
        created = now - timedelta(minutes=minutes_ago)
        status = random.choice(STATUSES)
        pl_id = pipeline_cycle[i % len(pipeline_cycle)]
        task_id = uuid.uuid4()
        session.add(
            TaskRecord(
                task_id=str(task_id),
                agent_name=agent_name,
                status=status,
                input_summary=summary,
                output={"result": "ok", "agent": agent_name, "study_id": sid}
                if status == "completed"
                else None,
                error="Compliance policy blocked: PHI scope exceeded"
                if status == "compliance_blocked"
                else ("Agent runner timeout" if status == "failed" else None),
                audit_log_ids=[str(uuid.uuid4()), str(uuid.uuid4())],
                pipeline_id=pl_id,
                pipeline_name=pipeline_names[pl_id],
                created_at=created,
            )
        )
    await session.flush()
    log.info("Tasks done.")

    # --- Audit logs (60 entries spread over the past 7 days) ---
    log.info("Seeding audit logs...")
    for i in range(60):
        minutes_ago = random.randint(2, 60 * 24 * 7)
        ts = now - timedelta(minutes=minutes_ago)
        action = random.choice(AUDIT_ACTIONS)
        src = random.choice(IMAGING_AGENTS + DIAGNOSTICS_AGENTS)
        dest = random.choice(IMAGING_AGENTS + DIAGNOSTICS_AGENTS + ["orchestrator", "compliance"])
        verdict = random.choice(VERDICTS)
        content = f"{action}:{src}:{dest}:{ts.isoformat()}"
        session.add(
            AuditLog(
                timestamp=ts,
                source_agent=src,
                dest_agent=dest,
                task_id=uuid.uuid4(),
                action=action,
                content_hash=_fake_hash(content),
                signature=_fake_signature(),
                policy_version="hipaa_default_v1",
                verdict=verdict,
                details={
                    "study_id": random.choice(STUDY_IDS),
                    "patient_id": random.choice(PATIENT_IDS),
                    "modality": random.choice(MODALITIES),
                    "policy_rule": f"rule_{random.randint(1, 10)}",
                },
            )
        )
    await session.flush()
    log.info("Audit logs done.")

    await session.commit()
    log.info("Seed complete.")


async def main():
    from sqlalchemy import text as sa_text

    log.info("Connecting to: %s", DATABASE_URL.split("@")[-1])
    engine = create_async_engine(DATABASE_URL, echo=False)

    # Import all models so create_all knows about them
    from .models.agent_config import AgentConfig  # noqa: F401
    from .models.audit_log import AuditLog  # noqa: F401
    from .models.base import Base
    from .models.mcp_caller import MCPCaller  # noqa: F401
    from .models.pipeline import Pipeline  # noqa: F401
    from .models.task_record import TaskRecord  # noqa: F401
    from .models.user import User  # noqa: F401
    from .models.workspace import Workspace  # noqa: F401
    from .models.workspace_member import WorkspaceMember  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        log.info("Schema created / verified.")

        # Compliance DB role
        await conn.execute(
            sa_text("""
            DO $$ BEGIN
                IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'compliance') THEN
                    CREATE ROLE compliance WITH LOGIN PASSWORD 'compliance';
                END IF;
            END $$;
        """)
        )
        await conn.execute(sa_text("GRANT CONNECT ON DATABASE healthoyster TO compliance;"))
        await conn.execute(sa_text("GRANT USAGE ON SCHEMA public TO compliance;"))
        await conn.execute(sa_text("GRANT INSERT ON TABLE audit_logs TO compliance;"))
        await conn.execute(sa_text("GRANT SELECT ON TABLE audit_logs TO compliance;"))
        await conn.execute(sa_text("GRANT SELECT ON TABLE agent_configs TO compliance;"))
        log.info("Compliance role configured.")

        # Admin user
        await conn.execute(
            sa_text("""
            INSERT INTO users (id, email, name, is_admin, is_active, created_at, updated_at)
            VALUES (gen_random_uuid(), 'admin@healthoyster.local', 'Admin', true, true, now(), now())
            ON CONFLICT (email) DO NOTHING;
        """)
        )
        log.info("Admin user ensured.")

    Session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    imaging_pipeline_id = uuid.uuid4()
    diagnostics_pipeline_id = uuid.uuid4()

    async with Session() as session:
        await seed(session, imaging_pipeline_id, diagnostics_pipeline_id)

    await engine.dispose()
    log.info("Done.")


if __name__ == "__main__":
    asyncio.run(main())
