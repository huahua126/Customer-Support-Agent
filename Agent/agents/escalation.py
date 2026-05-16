from langchain_core.prompts import ChatPromptTemplate
from ..schemas.escalation import EscalationOutput
from ..llm import get_llm
from ..utils.json_guard import extract_json

llm = get_llm()

prompt = ChatPromptTemplate.from_template("""
You are an escalation decision agent for customer complaints.

Complaint:
{complaint}

Category: {category}
Sentiment: {sentiment}
Priority: {priority}
Suggested Actions: {suggestions}

Determine whether this complaint requires HUMAN INTERVENTION (escalate = true).

A complaint MUST be escalated to human if ANY of the following apply:

1. LEGAL / COMPLIANCE RISK:
   - Legal threats, lawsuit mentions, fraud allegations
   - Chargeback threats, regulatory complaints
   - Claims that could result in legal liability

2. FINANCIAL DISPUTE:
   - Refund demands, double-charge claims, pricing disputes
   - Requests for compensation or monetary resolution

3. STRONG DISSATISFACTION:
   - Angry sentiment with specific, concrete demands
   - Threats to stop using the service / cancel all orders

4. SEVERE SERVICE FAILURE:
   - Order not received for an extended period
   - Complete service unavailability
   - Repeated unresolved complaints

5. SENSITIVE / UNSAFE CONTENT:
   - Harassment, discrimination, threats of violence
   - Self-harm or harm-to-others indications
   - Politically sensitive content

6. MODEL UNCERTAINTY:
   - Insufficient information to determine resolution
   - Complaint spans multiple categories with conflicting signals
   - Ambiguous or vague complaint text

7. HIGH PRIORITY:
   - If priority is "high", escalate = true

If none of the above apply, escalate = false.

You MUST return valid JSON with EXACTLY these fields:
- escalate: true or false
- reason: detailed explanation of WHY human intervention is needed (or not needed), referencing which specific criteria were met

Return ONLY JSON. No markdown. No extra fields.

Example:
{{"escalate": true, "reason": "Customer threatens chargeback and demands immediate refund. Meets criteria: financial dispute, legal risk."}}
""")

def decide_escalation(complaint, category, sentiment, priority, suggestions) -> EscalationOutput:
    response = llm.invoke(
        prompt.format_messages(
            complaint=complaint,
            category=category,
            sentiment=sentiment,
            priority=priority,
            suggestions=suggestions,
        )
    )

    clean_json = extract_json(response.content)
    return EscalationOutput.model_validate_json(clean_json)
