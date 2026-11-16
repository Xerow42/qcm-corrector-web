import { LoginCard } from "@/components/auth/LoginCard";

export default function ProfLoginPage() {
  return <LoginCard eyebrow="Connexion professeur" title="Espace enseignant" emailPlaceholder="professeur@example.com" href="/qcms" role="enseignant" />;
}
