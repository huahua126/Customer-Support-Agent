import React from "react";
import { useTranslation } from "react-i18next";

export default function ComplaintCard({ complaint, onResolve, onDelete }) {
  const { t } = useTranslation();

  return (
    <div className="bg-white p-4 rounded shadow">
      <div className="flex justify-between">
        <div>
          <p className="font-semibold">{complaint.email}</p>
          <p className="text-sm text-gray-500">{t("complaintCard.order")}: {complaint.order_id}</p>
        </div>
        <span className="text-sm px-2 py-1 rounded bg-gray-200">
          {complaint.status}
        </span>
      </div>

      <p className="mt-2">{complaint.complaint_text}</p>

      <div className="mt-2 flex gap-2 text-sm">
        <span>{t("complaintCard.priority")}: {complaint.priority || t("complaintCard.na")}</span>
        <span>{t("complaintCard.escalated")}: {complaint.escalation_required ? t("complaintCard.yes") : t("complaintCard.no")}</span>
        <span>{t("complaintCard.emailSent")}: {complaint.email_sent ? t("complaintCard.yes") : t("complaintCard.no")}</span>
      </div>

      <div className="mt-4 flex gap-2">
        {complaint.status !== "resolved" && (
          <button
            onClick={() => onResolve(complaint.id)}
            className="bg-green-600 text-white px-3 py-1 rounded"
          >
            {t("complaintCard.markResolved")}
          </button>
        )}
        <button
          onClick={() => onDelete(complaint.id)}
          className="bg-red-600 text-white px-3 py-1 rounded"
        >
          {t("complaintCard.delete")}
        </button>
      </div>
    </div>
  );
}
