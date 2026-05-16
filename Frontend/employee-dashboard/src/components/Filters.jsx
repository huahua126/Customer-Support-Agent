import React from "react";
import { useTranslation } from "react-i18next";

export default function Filters({ filters, setFilters }) {
  const { t } = useTranslation();

  return (
    <div className="flex gap-4 mb-4">
      <select
        className="border p-2 rounded"
        value={filters.status}
        onChange={(e) => setFilters({ ...filters, status: e.target.value })}
      >
        <option value="">{t("filters.allStatus")}</option>
        <option value="new">{t("filters.new")}</option>
        <option value="escalated">{t("filters.escalated")}</option>
        <option value="resolved">{t("filters.resolved")}</option>
      </select>

      <select
        className="border p-2 rounded"
        value={filters.priority}
        onChange={(e) => setFilters({ ...filters, priority: e.target.value })}
      >
        <option value="">{t("filters.allPriority")}</option>
        <option value="high">{t("filters.high")}</option>
        <option value="medium">{t("filters.medium")}</option>
        <option value="low">{t("filters.low")}</option>
      </select>
    </div>
  );
}
