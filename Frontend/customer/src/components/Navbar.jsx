import { useAuth } from "../context/AuthContext";
import { useTranslation } from "react-i18next";

export default function Navbar() {
  const { user, logout } = useAuth();
  const { t } = useTranslation();

  return (
    <div className="bg-white shadow p-4 flex justify-between">
      <h1 className="font-bold">{t("nav.title")}</h1>
      {user && (
        <button onClick={logout} className="text-red-600">
          {t("nav.logout")}
        </button>
      )}
    </div>
  );
}
