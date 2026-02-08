import json
import logging
import google.generativeai as genai
from typing import List, Dict
from .models import AnalyzeResponse, Rule, AnalyzeRequest
from .vector_store import VectorStore

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RAGService:
    def __init__(self, vector_store: VectorStore, api_key: str):
        self.vector_store = vector_store
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('models/gemini-2.5-flash') 

    def analyze(self, request: AnalyzeRequest) -> AnalyzeResponse:
        query = f"{request.question}\nScenario: {request.scenario}"
        
        # 1. Retrieve relevant rules
        logger.info(f"Searching for rules relevant to: {query[:50]}...")
        retrieved_rules = self.vector_store.search(query, k=8)
        
        if not retrieved_rules:
            logger.warning("No rules retrieved.")
            return AnalyzeResponse(corep_template=[], audit_log=[], warnings=["No relevant regulatory rules found."])

        # 2. Construct Prompt
        rules_context = "\n".join([self._format_rule_for_prompt(r) for r in retrieved_rules])
        
        system_prompt = """You are a PRA COREP (Common Reporting) Regulatory Assistant.
        Your task is to populate a structured COREP C 01.00 reporting template based ONLY on the provided regulatory rules and the user's scenario.
        
        STRICT RULES:
        1. OPERATE ONLY ON THE PROVIDED KNOWLEDGE BASE. Do not hallucinate external regulations.
        2. If no rule lists a specific item mentioned in the scenario, do not invent a reporting line.
        3. If the scenario implies a standard item (like Share Premium) and you have a rule for it, map it.
        4. If the retrieved rules do not cover the user's question, output an empty template and state "Insufficient regulatory basis" in warnings.
        5. For the 'value' field:
           - If the scenario provides specific numbers (e.g., "100 million"), use them.
           - If not, use "Not calculated" or a qualitative description of what should be entered.
        6. You MUST return VALID JSON matching the specified schema.
        7. citation: You MUST cite the `rule_id` in `justification_rules` for every row.
        """

        user_prompt = f"""
        KNOWLEDGE BASE (RETRIEVED RULES):
        {rules_context}

        USER SCENARIO:
        Question: {request.question}
        Scenario Details: {request.scenario}

        OUTPUT FORMAT (JSON):
        {{
          "corep_template": [
            {{
              "corep_row": "r010",
              "description": "Description...",
              "value": "...",
              "justification_rules": ["RULE_ID_1", "RULE_ID_2"]
            }}
          ],
          "audit_log": [
            {{
              "rule_id": "RULE_ID_1",
              "concept": "...",
              "legal_reference": "..."
            }}
          ],
          "warnings": ["..."]
        }}
        """

        # 3. Call LLM
        try:
            logger.info("Calling Gemini LLM...")
            response = self.model.generate_content(
                contents=[system_prompt, user_prompt],
                generation_config={
                    "response_mime_type": "application/json"
                }
            )
            
            response_text = response.text
            # Clean up potential markdown blocks if JSON mode doesn't catch perfectly (though response_mime_type usually does)
            if response_text.startswith("```json"):
                response_text = response_text[7:-3]
            elif response_text.startswith("```"):
                response_text = response_text[3:-3]
                
            data = json.loads(response_text)
            
            # 4. Parse and Validate
            return AnalyzeResponse(**data)

        except Exception as e:
            logger.error(f"Error during RAG analysis: {e}")
            return AnalyzeResponse(
                corep_template=[],
                audit_log=[],
                warnings=[f"System Error: {str(e)}"]
            )

    def _format_rule_for_prompt(self, rule: Rule) -> str:
        ref = f"{rule.legal_reference.regulation} Art {rule.legal_reference.article}"
        if rule.legal_reference.paragraph:
            ref += f"({rule.legal_reference.paragraph})"
            
        return f"""
        ---
        ID: {rule.rule_id}
        Concept: {rule.concept}
        Row: {rule.corep_row} ({rule.capital_tier})
        Reference: {ref}
        Text: {rule.rule_text}
        Instruction: {rule.corep_instruction_reference.instruction_row if rule.corep_instruction_reference else 'N/A'}
        ---
        """
