from langgraph.graph import StateGraph, END
from .state import ComplaintState

from .agents.categorizer import categorize
from .agents.sentiment import analyze_sentiment
from .agents.priority import assign_priority
from .agents.response import generate_email_response
from .agents.suggestion import suggest_actions
from .agents.reevaluate import reevaluate_priority
from .agents.escalation import decide_escalation
from .agents.validation import validate_complaint

from .utils.memory_store import store_high_priority


def validation_node(state):
    result = validate_complaint(state["complaint_text"])
    state["is_valid"] = result.is_valid
    state["validation_reason"] = result.reason
    return state


def categorize_node(state):
    state["category"] = categorize(state["complaint_text"]).category
    return state


def sentiment_node(state):
    state["sentiment"] = analyze_sentiment(state["complaint_text"]).sentiment
    return state


def priority_node(state):
    result = assign_priority(
        state["complaint_text"],
        state["category"],
        state["sentiment"]
    )
    state["priority"] = result.priority
    state["priority_reason"] = result.reason
    return state


def suggestion_node(state):
    result = suggest_actions(
        state["complaint_text"],
        state["category"],
        state["priority"]
    )
    state["suggestions"] = result.actions
    return state


def escalation_node(state):
    result = decide_escalation(
        state["complaint_text"],
        state["category"],
        state["sentiment"],
        state["priority"],
        state["suggestions"]
    )
    state["escalation_required"] = result.escalate
    state["escalation_reason"] = result.reason

    if result.escalate:
        try:
            store_high_priority(state)
        except Exception:
            pass

    return state


def response_node(state):
    result = generate_email_response(
        complaint_text=state["complaint_text"],
        category=state["category"],
        sentiment=state["sentiment"],
        priority=state["priority"],
        suggestions=state["suggestions"],
        escalation_required=state.get("escalation_required", False),
    )
    state["response_email"] = result.body
    state["response_subject"] = result.subject
    return state


def reevaluate_node(state):
    result = reevaluate_priority(
        state["complaint_text"],
        state["priority"],
        state["response_email"],
        state["suggestions"]
    )
    state["reevaluated_priority"] = result.updated_priority
    return state


def route_after_validation(state):
    if not state["is_valid"]:
        return END
    return "categorize"


def build_graph():
    graph = StateGraph(ComplaintState)

    graph.add_node("validate", validation_node)
    graph.add_node("categorize", categorize_node)
    graph.add_node("sentiment", sentiment_node)
    graph.add_node("priority", priority_node)
    graph.add_node("suggestion", suggestion_node)
    graph.add_node("escalation", escalation_node)
    graph.add_node("response", response_node)
    graph.add_node("reevaluate", reevaluate_node)

    graph.set_entry_point("validate")
    graph.add_conditional_edges("validate", route_after_validation)
    graph.add_edge("categorize", "sentiment")
    graph.add_edge("sentiment", "priority")
    graph.add_edge("priority", "suggestion")
    graph.add_edge("suggestion", "escalation")
    graph.add_edge("escalation", "response")
    graph.add_edge("response", "reevaluate")
    graph.add_edge("reevaluate", END)

    return graph.compile()
