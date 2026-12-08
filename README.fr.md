# analog-bench-audit

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

Une compétence portable au format Agent Skills pour **examiner individuellement les exercices d’un benchmark de conception de circuits analogiques**. Elle vérifie que l’énoncé est clair, que l’exercice peut être résolu avec les éléments fournis, que la solution de référence est correcte et que le barème permet une correction équitable. Elle ne note pas les réponses et n’évalue pas le benchmark dans son ensemble.

## Prise en main

1. Copiez le dossier [`skills/analog-bench-audit/`](skills/analog-bench-audit/) en entier dans un emplacement de compétences reconnu par votre outil. Laissez `SKILL.md` et `references/` ensemble.
2. Demandez à votre agent : « Utilise `analog-bench-audit` pour examiner `./items/ota-001`. » Vous pouvez aussi fournir directement les éléments d’un seul exercice en indiquant leur rôle.

Si votre outil ne prend pas en charge les compétences, transmettez au modèle la [consigne d’audit autonome](skills/analog-bench-audit/references/audit-item.md) et les éléments d’un exercice. Les deux modes utilisent le même barème. Aucun environnement d’exécution ni simulateur n’est fourni.

## Éléments à fournir

- L’**énoncé exact** présenté à la personne qui résout l’exercice.
- Les **fichiers accessibles à cette personne**, ou la confirmation qu’il n’y en a pas. Indiquez séparément les éléments réservés à l’audit.
- La **solution de référence** (*golden answer*), avec les calculs, la netlist ou les résultats d’exécution qui l’étayent.
- Le **barème de correction des réponses**. Ce barème fait partie des éléments examinés ; ce n’est pas celui utilisé pour noter la qualité de l’exercice.

Aucun format de dossier n’est imposé. Un manifeste ou des indications explicites sur le rôle et la visibilité des fichiers permettent de savoir ce qui était réellement accessible. Ne fournissez que les éléments que le fournisseur du modèle est autorisé à traiter.

## Faut-il résoudre l’exercice ou exécuter un test ?

**Pas nécessairement. Commencez par lire les éléments fournis et vérifiez uniquement les affirmations qui peuvent changer le verdict.** Un calcul indépendant peut suffire pour un exercice analytique. Pour une spécification qui dépend d’un simulateur ou d’un autre outil, des résultats existants peuvent suffire s’ils couvrent les bonnes grandeurs dans les conditions prévues. Sinon, indiquez le test minimal utile, par exemple une mesure de marge de phase sous la charge spécifiée. Ne l’exécutez qu’avec une autorisation explicite et dans un environnement de confiance. La compétence n’inclut aucun simulateur et n’exécute pas automatiquement les commandes de l’exercice.

## Résultat de l’audit

Le [barème d’audit versionné](skills/analog-bench-audit/references/audit-item.md) compte dix critères : clarté et spécifications (20 points), entrées et reproductibilité (20), solution de référence (25), barème de correction (25), équité (10). Le rapport cite ses sources et propose des corrections. Si un critère ne peut pas être vérifié, le total n’est pas calculé : le critère ne vaut pas zéro pour autant. Le statut de publication est distinct : `needs_revision` si un défaut bloquant est confirmé, `incomplete` s’il reste des vérifications à faire sans défaut bloquant confirmé, ou `ready` si tous les critères ont été évalués et qu’aucun défaut bloquant n’a été confirmé.

Le rapport recommande aussi de créer ou de réutiliser un outil de vérification automatique, de corriger d’abord l’exercice, de différer l’automatisation ou de conserver une correction manuelle. Il distingue l’intérêt de l’automatisation de l’effort de mise en œuvre et précise ce qui relève encore du jugement humain. L’absence d’un tel outil ne réduit pas le score et ne bloque pas la publication à elle seule.

L’[exemple de rapport](examples/audit-report.md) présente le détail des points, un défaut bloquant et deux cas qui mettent le barème à l’épreuve. Le score aide à la relecture ; ce n’est pas une mesure validée. Le [test de calibration](calibration/README.md) évalue l’auditeur sur des exercices synthétiques. Il n’est pas nécessaire pour utiliser la compétence.

## Licence

[MIT](LICENSE). Si vous redistribuez la compétence séparément, conservez la mention de droit d’auteur et le texte de la licence.
