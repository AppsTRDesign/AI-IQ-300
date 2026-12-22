import { Cloud } from "lucide-react";
import { useT } from "../../lib/store";
import { Card } from "./parts";
import { ServiceCard } from "./ServiceCard";

// Settings page: CloudVoicesCard.
// Cloud voices with the user's own key: their voices join every voice picker; used only when chosen (never by the
// automatic fallback), since each sentence spends the service's credits.
const CLOUD_TTS = [
  { id: "elevenlabs", name: "ElevenLabs", secret: "elevenlabs_api_key", ph: "sk_…", desc: "ct_elevenlabs_desc", doc: "https://elevenlabs.io/app/settings/api-keys" },
  { id: "openai", name: "OpenAI TTS (gpt-4o-mini-tts)", secret: "openai_api_key", ph: "sk-…", desc: "ct_openai_desc", doc: "https://platform.openai.com/docs/guides/text-to-speech" },
  { id: "google", name: "Google Cloud Text-to-Speech", secret: "google_tts_api_key", ph: "AIza…", desc: "ct_google_desc", doc: "https://cloud.google.com/text-to-speech/docs" },
  { id: "gemini", name: "Gemini TTS", secret: "gemini_api_key", ph: "AIza…", desc: "ct_gemini_desc", doc: "https://ai.google.dev/gemini-api/docs/speech-generation" },
  { id: "azure", name: "Azure AI Speech", secret: "azure_speech_key", ph: "…", desc: "ct_azure_desc", doc: "https://learn.microsoft.com/azure/ai-services/speech-service/",
    fields: [{ field: "azure_region", label: "ct_azure_region", desc: "ct_azure_region_desc", ph: "westeurope" }] },
];

export default function CloudVoices({ onChanged }) {
  const t = useT();
  return (
    <Card title={<span className="flex items-center gap-2"><Cloud size={15} className="text-indigo-500" />{t("ct_title")} <span className="text-xs font-normal text-subtle">{CLOUD_TTS.length}</span></span>} desc={t("ct_desc")}>
      {CLOUD_TTS.map((svc) => <ServiceCard key={svc.id} svc={svc} section="voice_cloud" kind="voice" onTested={onChanged} />)}
    </Card>
  );
}
