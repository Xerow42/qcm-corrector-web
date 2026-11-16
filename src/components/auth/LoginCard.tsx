"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { apiPost } from "@/lib/api/http";
import { saveAccessToken } from "@/lib/auth";

type LoginCardProps = {
  eyebrow: string;
  title: string;
  emailPlaceholder: string;
  href: string;
  role: "admin" | "enseignant";
};

type LoginResponse = { access_token: string; token_type: string };

export function LoginCard({ eyebrow, title, emailPlaceholder, href, role }: LoginCardProps) {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const result = await apiPost<LoginResponse>("/api/auth/login", { email, password, role });
      saveAccessToken(result.access_token);
      router.push(href);
      router.refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Connexion impossible");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="auth-card" onSubmit={submit}>
      <p className="eyebrow">{eyebrow}</p>
      <h2>{title}</h2>
      <label>Email<input type="email" placeholder={emailPlaceholder} autoComplete="username" required value={email} onChange={(event) => setEmail(event.target.value)} /></label>
      <label>Mot de passe<input type="password" placeholder="Mot de passe" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} /></label>
      {error ? <p role="alert" className="text-danger">{error}</p> : null}
      <button className="button" type="submit" disabled={busy}>{busy ? "Connexion..." : "Entrer"}</button>
    </form>
  );
}
