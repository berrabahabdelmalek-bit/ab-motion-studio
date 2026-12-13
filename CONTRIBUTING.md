# Contribuer à AB Motion Studio

Les contributions (correctifs, nouveaux styles visuels, améliorations de documentation ou tests) sont les bienvenues.

## Workflow recommandé

1. Forkez le dépôt et créez une branche dédiée (`feat/mon-style` ou `fix/mon-correctif`).
2. Installez les dépendances :
   ```bash
   pip install -r requirements.txt
   ```
3. Vérifiez que les tests unitaires passent avant d'ouvrir une Pull Request :
   ```bash
   python -m unittest discover -s tests -p "test_unit_ci.py" -v
   ```
4. N'incluez jamais de vidéos MP4 volumineuses, de clés API ni de bibliothèques tierces sous licence incompatible (voir `THIRD_PARTY_NOTICES.md`).
