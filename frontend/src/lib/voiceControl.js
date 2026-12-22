// Voice task control: continuous speech recognition. A whole utterance that is a command runs it ("send", "stop",
// "approve"...); an utterance ending with a word of `end` is dictated and sent; anything else is dictated into the
// message box. Listening pauses while an answer is read aloud, so the app never hears itself.
import { onSpeech, speakingId, speechLocale } from "./speech";

// end: only words that ask to send. "start" / "run" at the end belong to the sentence ("sunucuyu başlat" was sent as
// "sunucuyu").
const WORDS = {
  tr: {
    send: ["gönder", "başlat", "yolla", "çalıştır", "tamam gönder"],
    end: ["tamam gönder", "gönder"],
    stop: ["dur", "durdur", "iptal", "iptal et", "görevi durdur"],
    approve: ["onayla", "onay ver", "evet onayla", "izin ver"],
    deny: ["reddet", "hayır", "reddet onu", "izin verme"],
    new: ["yeni sohbet", "yeni konuşma"],
    clear: ["temizle", "metni sil"],
    read: ["oku", "sesli oku", "cevabı oku"],
    quiet: ["sus", "sessiz", "okumayı durdur"],
    off: ["dinlemeyi kapat", "komut modunu kapat", "sesli komutu kapat"],
  },
  en: {
    send: ["send", "start", "go", "send it", "submit"],
    end: ["send it", "send"],
    stop: ["stop", "cancel", "stop the task", "abort"],
    approve: ["approve", "yes approve", "allow", "accept"],
    deny: ["deny", "reject", "no", "decline"],
    new: ["new chat", "new conversation"],
    clear: ["clear", "clear text"],
    read: ["read", "read aloud", "read the answer"],
    quiet: ["quiet", "be quiet", "stop reading", "silence"],
    off: ["stop listening", "voice off", "turn off voice commands"],
  },
  de: {
    send: ["senden", "abschicken", "absenden", "schick es ab", "los", "starten"],
    end: ["abschicken", "absenden", "senden"],
    stop: ["stopp", "stop", "halt", "anhalten", "abbrechen", "aufgabe abbrechen"],
    approve: ["freigeben", "genehmigen", "erlauben", "zulassen", "bestätigen", "ja genehmigen"],
    deny: ["ablehnen", "nein", "nicht erlauben", "verweigern"],
    new: ["neuer chat", "neue unterhaltung"],
    clear: ["löschen", "text löschen", "leeren"],
    read: ["vorlesen", "lesen", "antwort vorlesen", "lies vor"],
    quiet: ["ruhe", "leise", "sei still", "nicht mehr vorlesen"],
    off: ["nicht mehr zuhören", "zuhören beenden", "sprachbefehle aus", "sprachbefehle ausschalten"],
  },
  fr: {
    send: ["envoyer", "envoie", "envoyez", "lancer", "vas y", "démarrer"],
    end: ["envoyer", "envoie", "envoyez"],
    stop: ["stop", "arrêter", "arrête", "annuler", "annule", "arrête la tâche"],
    approve: ["approuver", "approuve", "autoriser", "autorise", "accepter", "oui approuve"],
    deny: ["refuser", "refuse", "rejeter", "non"],
    new: ["nouvelle discussion", "nouvelle conversation", "nouveau chat"],
    clear: ["effacer", "efface", "effacer le texte"],
    read: ["lire", "lis", "lire à voix haute", "lis la réponse"],
    quiet: ["silence", "tais toi", "arrête de lire", "arrêter la lecture"],
    off: ["arrête d écouter", "arrêter l écoute", "désactiver les commandes vocales"],
  },
  pt: {
    send: ["enviar", "envia", "envie", "mandar", "iniciar", "começar"],
    end: ["enviar", "envia", "envie"],
    stop: ["parar", "pare", "para", "cancelar", "cancela", "parar a tarefa"],
    approve: ["aprovar", "aprova", "aprove", "permitir", "autorizar", "aceitar"],
    deny: ["negar", "recusar", "rejeitar", "não", "não permitir"],
    new: ["nova conversa", "novo chat", "novo bate papo"],
    clear: ["limpar", "limpar texto", "apagar texto"],
    read: ["ler", "leia", "ler em voz alta", "ler a resposta"],
    quiet: ["silêncio", "quieto", "parar de ler", "pare de ler"],
    off: ["parar de ouvir", "pare de ouvir", "desativar comandos de voz", "desligar comandos de voz"],
  },
  ja: {
    send: ["送信", "送信して", "送信する", "送って", "開始", "スタート"],
    end: ["送信して", "送信する", "送信"],
    stop: ["停止", "止めて", "ストップ", "中止", "キャンセル", "タスクを停止"],
    approve: ["承認", "承認する", "承認して", "許可", "許可する", "はい承認"],
    deny: ["拒否", "拒否する", "拒否して", "却下", "いいえ", "許可しない"],
    new: ["新しいチャット", "新規チャット", "新しい会話"],
    clear: ["消去", "消して", "クリア", "テキストを消して"],
    read: ["読んで", "読み上げ", "読み上げて", "答えを読んで", "回答を読んで"],
    quiet: ["静かに", "静かにして", "黙って", "読み上げを止めて"],
    off: ["聞くのをやめて", "音声コマンドをオフ", "音声コマンドをオフにして", "音声コマンドを終了"],
  },
  zh: {
    send: ["发送", "发出", "发送吧", "提交", "开始"],
    end: ["发送吧", "发送"],
    stop: ["停止", "停", "停下", "取消", "停止任务"],
    approve: ["批准", "同意", "允许", "是的批准"],
    deny: ["拒绝", "不同意", "不允许", "不", "不行"],
    new: ["新聊天", "新对话", "新建对话", "新建聊天"],
    clear: ["清空", "清除", "清除文字", "删除文字"],
    read: ["朗读", "读出来", "念出来", "朗读回答"],
    quiet: ["安静", "别读了", "停止朗读"],
    off: ["停止聆听", "关闭语音命令", "关闭语音控制", "别听了"],
  },
  ar: {
    send: ["أرسل", "إرسال", "ارسلها", "ابدأ", "نفذ"],
    end: ["أرسل", "إرسال", "ارسلها"],
    stop: ["توقف", "قف", "أوقف", "إلغاء", "ألغ", "أوقف المهمة"],
    approve: ["موافق", "موافقة", "أوافق", "وافق", "نعم أوافق", "اسمح"],
    deny: ["ارفض", "أرفض", "رفض", "لا", "لا تسمح"],
    new: ["محادثة جديدة", "دردشة جديدة"],
    clear: ["امسح", "امسح النص", "احذف النص"],
    read: ["اقرأ", "اقرأ بصوت عال", "اقرأ الجواب", "اقرأ الإجابة"],
    quiet: ["اسكت", "صمت", "هدوء", "توقف عن القراءة"],
    off: ["توقف عن الاستماع", "أوقف الأوامر الصوتية", "أغلق الأوامر الصوتية"],
  },
};


// Same length as the text it is given (the place of the last word is cut from the original): lower case by the spoken
// language's rules, one Arabic alef.
const fold = (s, lang) => s.toLocaleLowerCase(lang).replace(/[أإآ]/g, "ا");
const norm = (s, lang) => fold(s, lang).replace(/[.,!?;:"'’\-。、，！？；：؟،؛«»]+/g, " ").replace(/\s+/g, " ").trim();

// -> { cmd, text }: cmd is null for plain dictation; text is what to dictate (possibly with cmd "send").
export function parseUtterance(utterance, lang = "tr") {
  const words = WORDS[lang] || WORDS.en;
  const u = norm(utterance, lang);
  if (!u) return { cmd: null, text: "" };
  const spaced = lang !== "ja" && lang !== "zh"; // Japanese and Chinese are written without spaces
  const bare = (s) => (spaced ? s : s.replace(/ /g, ""));
  const is = (w) => bare(norm(w, lang)) === bare(u);
  for (const [cmd, list] of Object.entries(words)) if (cmd !== "end" && list.some(is)) return { cmd, text: "" };
  const raw = utterance.trim();
  for (const w of words.end) {  // "... gönder": dictate the rest, then send
    const at = fold(raw, lang).lastIndexOf(fold(w, lang));
    if (at < 1 || !u.endsWith((spaced ? " " : "") + norm(w, lang))) continue;
    const rest = raw.slice(0, at).replace(/[\s,.;:、。，；：،؛]+$/, "");
    if (!rest || (lang === "ja" && /[をにへでがはも]$/.test(rest))) continue; // "メールを送信" is part of the sentence
    return { cmd: "send", text: rest };
  }
  return { cmd: null, text: raw };
}

export function createVoiceControl({ lang, onResult, onState }) {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) return null;
  let rec = null, on = false, paused = false;
  const start = () => {
    if (!on || paused || rec) return;
    rec = new SR();
    rec.lang = speechLocale(lang);
    rec.continuous = true;
    rec.interimResults = false;
    rec.onresult = (e) => {
      for (let i = e.resultIndex; i < e.results.length; i++) {
        if (e.results[i].isFinal) onResult(parseUtterance(e.results[i][0].transcript, lang));
      }
    };
    rec.onerror = (e) => { if (e.error === "not-allowed" || e.error === "service-not-allowed") { on = false; onState("denied"); } };
    rec.onend = () => { rec = null; if (on && !paused) setTimeout(start, 250); };  // browsers stop after silence: restart
    try { rec.start(); } catch { rec = null; }
  };
  const stopRec = () => { if (rec) { try { rec.abort(); } catch {} rec = null; } };
  const off = onSpeech((id) => {  // pause while an answer is being read aloud
    paused = !!id;
    if (paused) stopRec(); else start();
  });
  return {
    enable() { on = true; paused = !!speakingId(); start(); onState("on"); },
    disable() { on = false; stopRec(); onState("off"); },
    dispose() { on = false; stopRec(); off(); },
  };
}
