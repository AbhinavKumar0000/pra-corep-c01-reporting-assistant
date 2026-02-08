from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field

class LegalReference(BaseModel):
    regulation: str
    article: str
    paragraph: Optional[str] = None

class CorepInstructionReference(BaseModel):
    template: str
    instruction_row: str

class UncertaintyFlag(BaseModel):
    level: str
    reason: Optional[str] = None

class Rule(BaseModel):
    rule_id: str
    concept: str
    rule_type: str
    capital_tier: str
    corep_row: str
    legal_reference: LegalReference
    corep_instruction_reference: Optional[CorepInstructionReference] = None
    calculation_impact: str
    rule_text: str
    conditions_or_notes: Optional[str] = None
    uncertainty_flag: UncertaintyFlag

class AnalyzeRequest(BaseModel):
    question: str
    scenario: str

class CorepRow(BaseModel):
    corep_row: str = Field(..., description="The row ID from the COREP template, e.g., 'r010'")
    description: str = Field(..., description="Description of the row item")
    value: str = Field(..., description="The value to report, or 'Not calculated' if numeric data is missing, or specific instructions")
    justification_rules: List[str] = Field(..., description="List of rule_ids that justify this entry")

class AuditLogEntry(BaseModel):
    rule_id: str
    concept: str
    legal_reference: str

class AnalyzeResponse(BaseModel):
    corep_template: List[CorepRow]
    audit_log: List[AuditLogEntry]
    warnings: List[str]
