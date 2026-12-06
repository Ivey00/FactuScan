export const authCopy = {
  login: {
    eyebrow: "VOTRE ESPACE COMPTABLE", title: "Heureux de vous retrouver.",
    description: "Connectez-vous à votre espace FactuScan.",
    submit: "Se connecter", pending: "Connexion…",
    alternate: "Vous découvrez FactuScan ?", link: "Créer un compte", href: "/register",
  },
  register: {
    eyebrow: "UN NOUVEAU DÉPART", title: "Créons votre espace.",
    description: "Un compte pour vous, un espace dédié à votre cabinet.",
    submit: "Créer mon espace", pending: "Création de votre espace…",
    alternate: "Vous avez déjà un compte ?", link: "Se connecter", href: "/login",
  },
} as const;
