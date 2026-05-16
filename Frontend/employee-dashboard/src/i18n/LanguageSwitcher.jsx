import { useTranslation } from "react-i18next";

export default function LanguageSwitcher() {
  const { i18n } = useTranslation();

  const toggleLanguage = () => {
    const next = i18n.language === "zh-CN" ? "en-US" : "zh-CN";
    i18n.changeLanguage(next);
  };

  return (
    <button
      onClick={toggleLanguage}
      className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-gray-600 hover:bg-gray-50 hover:text-gray-900 transition-all duration-200"
      title={i18n.language === "zh-CN" ? "Switch to English" : "切换到中文"}
    >
      <span className="text-sm font-medium">
        {i18n.language === "zh-CN" ? "EN" : "中文"}
      </span>
      <span className="text-xs text-gray-400">
        {i18n.language === "zh-CN" ? "English" : "简体中文"}
      </span>
    </button>
  );
}
