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
      className="flex items-center gap-2 w-full px-4 py-3 text-gray-500 hover:bg-gray-50 hover:text-gray-900 rounded-xl transition-colors font-medium text-sm"
      title={i18n.language === "zh-CN" ? "Switch to English" : "切换到中文"}
    >
      <span className="text-base">{i18n.language === "zh-CN" ? "EN" : "中文"}</span>
      <span className="text-xs text-gray-400">
        {i18n.language === "zh-CN" ? "English" : "简体中文"}
      </span>
    </button>
  );
}
