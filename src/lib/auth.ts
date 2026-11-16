const SESSION_KEY = "qcm_access_token";

export function readAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.sessionStorage.getItem(SESSION_KEY);
}

export function saveAccessToken(token: string): void {
  window.sessionStorage.setItem(SESSION_KEY, token);
}

export function clearAccessToken(): void {
  if (typeof window !== "undefined") window.sessionStorage.removeItem(SESSION_KEY);
}
