from Backend.db import SessionLocal
from Backend.crud import (
    get_new_complaints,
    mark_complaint_as_spam,
    update_complaint_result,
    update_complaint_status,
    mark_email_sent,
)

from Agent.graph import build_graph
from FinalisingAgent.resolution import decide_resolution
from Email.email_service import send_email
from Email.config import EMAIL_ADDRESS

app = build_graph()


def _send_internal_alert(
    complaint_text: str,
    category: str,
    sentiment: str,
    priority: str,
    escalation_reason: str,
    response_body: str,
    customer_email: str,
    order_id: str,
):
    subject = f"【紧急客诉处理】{category} - 优先级{priority} - 客户{customer_email}"

    body = (
        f"系统检测到一个需要紧急处理的客户投诉：\n\n"
        f"投诉原文：\n{complaint_text}\n\n"
        f"优先级：{priority}\n"
        f"是否需要人工处理：是\n"
        f"原因：{escalation_reason}\n\n"
        f"模型生成的客户回复草稿：\n---\n{response_body}\n---\n\n"
        f"客户信息：\n"
        f"  邮箱：{customer_email}\n"
        f"  订单号：{order_id}\n"
        f"  投诉类别：{category}\n"
        f"  情绪：{sentiment}\n"
    )

    try:
        send_email(
            to_email=EMAIL_ADDRESS,
            subject=subject,
            body=body,
        )
    except Exception as e:
        print(f"⚠️  Failed to send internal alert: {e}")


def process_complaints():
    db = SessionLocal()
    complaints = get_new_complaints(db)

    print(f"Found {len(complaints)} new complaints")

    for c in complaints:
        print(f"\nProcessing complaint {c.id}")

        try:
            result = app.invoke({"complaint_text": c.complaint_text})

            if result.get("is_valid") is False:
                print(f"🛑 Spam detected: {result['validation_reason']}")
                mark_complaint_as_spam(db, c.id, result["validation_reason"])
                continue

        except Exception as e:
            print(f"❌ Agent failed for complaint {c.id}: {e}")
            continue

        priority = result.get("reevaluated_priority")
        escalated = result.get("escalation_required")
        email_body = result.get("response_email")
        email_subject = result.get("response_subject") or "Regarding your recent support request"

        try:
            send_email(
                to_email=c.email,
                subject=email_subject,
                body=email_body,
            )
        except Exception as e:
            print(f"❌ Failed to send customer email for complaint {c.id}: {e}")

        try:
            mark_email_sent(db, c.id)
        except Exception as e:
            print(f"❌ Failed to mark email sent for complaint {c.id}: {e}")

        if escalated:
            try:
                _send_internal_alert(
                    complaint_text=c.complaint_text,
                    category=result.get("category", "unknown"),
                    sentiment=result.get("sentiment", "unknown"),
                    priority=priority or "unknown",
                    escalation_reason=result.get("escalation_reason", ""),
                    response_body=email_body or "",
                    customer_email=c.email,
                    order_id=c.order_id,
                )
            except Exception as e:
                print(f"❌ Failed to send internal alert for complaint {c.id}: {e}")

        try:
            decision = decide_resolution(
                complaint=c.complaint_text,
                priority=priority,
                escalated=escalated,
            )
        except Exception as e:
            print(f"❌ Resolution decision failed for complaint {c.id}: {e}")
            decision = None

        try:
            if decision is None:
                update_complaint_status(db, c.id, "escalated")
                print("⚠️  Fallback: marked as escalated due to resolution failure")
            elif decision.auto_resolve:
                update_complaint_status(db, c.id, "resolved")
                print("✅ Auto-resolved & email sent")
            else:
                update_complaint_status(db, c.id, "escalated")
                print("🚨 Escalated & acknowledgement email sent")

            update_complaint_result(
                db,
                complaint_id=c.id,
                priority=priority,
                escalated=not decision.auto_resolve if decision else True,
            )
        except Exception as e:
            print(f"❌ Failed to update DB for complaint {c.id}: {e}")

    db.close()
