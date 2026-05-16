import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, Loader2 } from "lucide-react";
import { useCart } from "../context/CartContext";
import { useTranslation } from "react-i18next";

export default function Processing() {
    const [step, setStep] = useState("processing"); // processing, success
    const navigate = useNavigate();
    const { clearCart } = useCart();
    const { t } = useTranslation();

    useEffect(() => {
        const timer1 = setTimeout(() => {
            setStep("success");
            clearCart();
        }, 2000);

        const timer2 = setTimeout(() => {
            // Automatically redirect to orders after success
        }, 4000);

        return () => {
            clearTimeout(timer1);
            clearTimeout(timer2);
        };
    }, [clearCart]);

    return (
        <div className="flex flex-col items-center justify-center h-[80vh] text-center">
            {step === "processing" && (
                <div className="animate-in fade-in zoom-in duration-500">
                    <Loader2 className="w-16 h-16 text-blue-600 animate-spin mb-4 mx-auto" />
                    <h2 className="text-2xl font-bold text-gray-800">{t("processing.processingTitle")}</h2>
                    <p className="text-gray-500 mt-2">{t("processing.processingSubtitle")}</p>
                </div>
            )}

            {step === "success" && (
                <div className="animate-in fade-in zoom-in duration-500">
                    <CheckCircle2 className="w-20 h-20 text-green-500 mb-4 mx-auto" />
                    <h2 className="text-3xl font-bold text-gray-800">{t("processing.successTitle")}</h2>
                    <p className="text-gray-500 mt-2 max-w-md mx-auto">
                        {t("processing.successSubtitle")}
                    </p>
                    <button
                        onClick={() => navigate("/orders")}
                        className="mt-8 px-6 py-3 bg-blue-600 text-white font-medium rounded-xl hover:bg-blue-700 transition-colors shadow-lg shadow-blue-200"
                    >
                        {t("processing.viewOrders")}
                    </button>
                </div>
            )}
        </div>
    );
}
