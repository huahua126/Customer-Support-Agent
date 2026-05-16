import re
from langchain_core.prompts import ChatPromptTemplate
from ..schemas.response import ResponseOutput
from ..llm import get_llm
from ..utils.json_guard import extract_json

llm = get_llm()

prompt = ChatPromptTemplate.from_template("""
You are a professional customer support response agent.

You must write a reply email to the customer based on their complaint. The reply must be:

1. CAUTIOUS, PROFESSIONAL, and POLITE — never use aggressive or dismissive language
2. PERSONALIZED — address the specific details mentioned in the complaint, not generic templates
3. IN THE SAME LANGUAGE AS THE COMPLAINT — detect the language of the complaint and reply in that language. Chinese complaint → Chinese reply. English complaint → English reply.
4. SAFE — STRICTLY FORBIDDEN:
   - Do NOT promise specific refund amounts, monetary compensation, or financial settlements
   - Do NOT admit legal liability or fault on behalf of the company
   - Do NOT guarantee specific resolution timelines (except for the human response notice below)
   - Do NOT make promises you cannot keep

Complaint text:
{complaint}

Context information:
- Category: {category}
- Sentiment: {sentiment}
- Priority: {priority}
- Suggested Actions: {suggestions}
- Requires Human Handling: {escalation_required}

IMPORTANT — Human handling notice:
If Requires Human Handling is True, you MUST add the following sentence at the END of your reply:
- For Chinese complaints: "我们已将您的问题转交给专门客服人员，将在24小时之内回复您。"
- For English complaints: "We have forwarded your case to a dedicated support specialist who will respond within 24 hours."
- For other languages: express the same meaning in the complaint's language.

You MUST return valid JSON with EXACTLY these two fields:
- subject: a concise email subject line in the SAME LANGUAGE as the complaint, summarizing the purpose (e.g., for Chinese: "关于您的投诉反馈", for English: "Regarding Your Recent Feedback")
- body: the full reply email body in the SAME LANGUAGE as the complaint, formatted as plain text with appropriate line breaks

Return ONLY valid JSON. No markdown. No extra text.

Example for Chinese:
{{"subject": "关于您订单问题的回复", "body": "尊敬的客户，\\n\\n感谢您联系我们...\\n\\n我们已将您的问题转交给专门客服人员，将在24小时之内回复您。"}}

Example for English:
{{"subject": "Regarding Your Recent Order", "body": "Dear Customer,\\n\\nThank you for reaching out to us...\\n\\nWe have forwarded your case to a dedicated support specialist who will respond within 24 hours."}}
""")

FALLBACK_RESPONSES = {
    "zh": {
        "needs_human": {
            "subject": "关于您的投诉反馈",
            "body": (
                "感谢您的来信。\n\n"
                "我们已经收到您的反馈，并高度重视您提出的问题。"
                "我们已将您的问题转交给专门客服人员，将在24小时之内回复您。\n\n"
                "感谢您的耐心等待。"
            ),
        },
        "auto": {
            "subject": "关于您的投诉反馈",
            "body": (
                "感谢您的来信。\n\n"
                "我们已经收到您的反馈，正在为您处理中。"
                "如有进一步信息，我们会及时与您联系。\n\n"
                "感谢您的支持。"
            ),
        },
    },
    "en": {
        "needs_human": {
            "subject": "Regarding Your Feedback",
            "body": (
                "Thank you for contacting us.\n\n"
                "We have received your feedback and take your concerns seriously. "
                "We have forwarded your case to a dedicated support specialist "
                "who will respond within 24 hours.\n\n"
                "Thank you for your patience."
            ),
        },
        "auto": {
            "subject": "Regarding Your Feedback",
            "body": (
                "Thank you for reaching out to us.\n\n"
                "We have received your feedback and are working on addressing it. "
                "We will contact you if we need further information.\n\n"
                "Thank you for your support."
            ),
        },
    },
}


def _detect_language(text: str) -> str:
    """Detect whether text is primarily Chinese or English.

    Used only for fallback template selection.
    Normal path relies on the LLM's built-in language detection.
    """
    if not text:
        return "en"
    cjk_count = len(re.findall(r"[一-鿿㐀-䶿]", text))
    total_chars = len(re.sub(r"\s", "", text))
    if total_chars > 0 and cjk_count / total_chars > 0.15:
        return "zh"
    return "en"


def generate_email_response(
    complaint_text: str,
    category: str,
    sentiment: str,
    priority: str,
    suggestions: list,
    escalation_required: bool,
) -> ResponseOutput:
    try:
        response = llm.invoke(
            prompt.format_messages(
                complaint=complaint_text,
                category=category,
                sentiment=sentiment,
                priority=priority,
                suggestions=suggestions,
                escalation_required=escalation_required,
            )
        )

        clean_json = extract_json(response.content)
        return ResponseOutput.model_validate_json(clean_json)

    except Exception as e:
        print(f"⚠️  Response LLM failed, using fallback template: {e}")
        lang = _detect_language(complaint_text)
        templates = FALLBACK_RESPONSES.get(lang, FALLBACK_RESPONSES["en"])
        key = "needs_human" if escalation_required else "auto"
        fb = templates[key]
        return ResponseOutput(subject=fb["subject"], body=fb["body"])
