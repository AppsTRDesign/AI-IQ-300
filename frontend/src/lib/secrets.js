// Known key formats (Sorun 50): shown masked in anything that leaves the app as text (the steps export, a copy). The
// server masks the same formats in traces and logs (backend/app/config.py, redact).
const KEYS = /\b(aiiq_|sk-ant-|sk-proj-|sk-or-|sk-|ghp_|gho_|ghs_|ghu_|github_pat_|glpat-|xox[abprs]-|nvapi-|hf_|AIza|npm_|AKIA|tvly-)[A-Za-z0-9_\-]{12,}/g;
const JWT = /\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}/g;
const BEARER = /\b(Bearer\s+)[A-Za-z0-9._~+/=-]{16,}/gi;
export const maskSecrets = (text) => String(text ?? "").replace(KEYS, "$1****").replace(JWT, "eyJ****").replace(BEARER, "$1****");
