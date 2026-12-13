# Politique de sécurité

## Signaler une vulnérabilité

Si vous découvrez une faille de sécurité (par exemple une injection de commande dans le pipeline FFmpeg ou un problème de traversée de chemin dans le serveur HTTP local), **n'ouvrez pas d'issue publique**.

Utilisez la fonction **Private Vulnerability Reporting** de GitHub (onglet *Security → Advisories → Report a vulnerability*) ou contactez le mainteneur via son profil GitHub.

## Bonnes pratiques

- Le serveur HTTP local de `render_html_frames.py` écoute uniquement sur `127.0.0.1` et sert des fichiers locaux pendant la durée du rendu.
- Aucune clé API n'est requise pour le moteur de rendu local.
