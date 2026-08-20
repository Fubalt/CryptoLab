# 🛡️ Politique de Sécurité — CryptoLab

## ⚠️ Avertissement Fondamental

**CryptoLab est une application éducative et expérimentale de paper trading uniquement.**

- **Zéro Clé API Privée** : Ce projet ne requiert, ne stocke et ne manipule **aucune clé API privée**, aucun mot de passe d'exchange, ni aucune phrase secrète (seed phrase / clé privée de portefeuille).
- **Zéro Ordre Réel** : Aucun ordre réel n'est exécuté sur le marché. Toutes les simulations sont locales avec de l'argent virtuel.
- **Données Publiques Uniquement** : Les données de cours sont extraites exclusivement depuis les flux d'API REST publics de Coinbase Advanced.

---

## 🔒 Bonnes Pratiques pour les Contributeurs & Utilisateurs

1. **Ne jamais committer de fichiers `.env` ou `.env.local`** contenant des informations sensibles.
2. **Ne jamais ajouter de credentials privés** dans le code ou les tests.
3. Toujours vérifier que `.gitignore` exclut les bases de données locales (`*.db`, `*.sqlite`), les journaux (`*.log`), et les caches d'exécution.

---

## 🚨 Signalement d'une Vulnérabilité

Si vous découvrez un problème de sécurité potentiel dans ce dépôt :
- Merci de **ne pas ouvrir d'issue publique**.
- Veuillez contacter le responsable du projet via GitHub Security Advisories ou par courriel privé.
- Toute vulnérabilité signalée de manière responsable sera traitée avec la plus haute priorité.
