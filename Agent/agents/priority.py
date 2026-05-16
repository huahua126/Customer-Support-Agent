from langchain_core.prompts import ChatPromptTemplate
from ..schemas.priority import PriorityOutput
from ..llm import get_llm
from ..utils.json_guard import extract_json
from .policy_agent import detect_high_priority_keywords

llm = get_llm()

prompt = ChatPromptTemplate.from_template("""
You are a priority assessment agent for customer complaints.

Complaint:
{complaint}

Category: {category}
Sentiment: {sentiment}

Keyword rule hint: {rule_hint}

Evaluate the complaint holistically and assign a priority level.

Consider:
- Severity of the issue (financial impact, service disruption, personal harm)
- Emotional intensity of the customer (angry customers need faster attention)
- Urgency (time-sensitive issues, legal exposure)
- Customer value / churn risk
- Whether the issue can be resolved automatically or requires human intervention

Rules for reference (use your judgment, keyword rules are advisory only):
- Angry + payment or delivery issues → usually high
- Legal threats, fraud, chargeback → high
- Neutral feedback → usually low
- Damaged/wrong product, delivery delay → usually medium
- Otherwise → medium

You MUST return valid JSON with EXACTLY these fields:
- priority: one of ["low", "medium", "high"]
- reason: a detailed explanation of WHY this priority was chosen, referencing specific complaint details

Return ONLY JSON. No markdown. No extra fields.
""")

def assign_priority(complaint, category, sentiment) -> PriorityOutput:
    rule_high = detect_high_priority_keywords(complaint)
    rule_hint = (
        "Keyword rules flagged this as potentially HIGH priority."
        if rule_high
        else "No high-priority keywords detected by keyword rules."
    )

    response = llm.invoke(
        prompt.format_messages(
            complaint=complaint,
            category=category,
            sentiment=sentiment,
            rule_hint=rule_hint,
        )
    )

    clean_json = extract_json(response.content)
    return PriorityOutput.model_validate_json(clean_json)
