import React from "react";
import { useTranslation } from "react-i18next";

export default function Navbar() {
  const { t } = useTranslation();

  return (
    <div className="bg-black text-white shadow p-4 text-xl font-bold">
      {t("nav.title")}
    </div>
  );
}
