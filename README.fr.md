# Bouygues Telecom Entreprises pour Home Assistant

*[English](README.md)*

Intégration Home Assistant qui lit la consommation d'une ligne mobile **Bouygues Telecom Entreprises** (espace client Entreprises, vue utilisateur) : data, appels, SMS et hors forfait du cycle de facturation en cours.

Elle utilise la même API que l'application officielle **Bouygues Telecom - Entreprises**. L'espace client met ses compteurs à jour plusieurs fois par jour ; l'intégration les lit toutes les heures.

## Prérequis

- Home Assistant 2026.11 ou plus récent
- Un identifiant de l'espace client Bouygues Telecom Entreprises (`espaceclient.bouyguestelecom-entreprises.fr`), en vue **utilisateur**. Les offres Pro gérées sur `mon-compte.bouyguestelecom.fr` ne sont pas prises en charge.

## Installation

### Marketplace (recommandé)

1. Marketplace → ⋮ → **Dépôts personnalisés** → collez `https://github.com/srThibaultP/ha-bouygues-entreprises` → catégorie **Intégration**
2. Installez **Bouygues Telecom Entreprises**
3. Redémarrez Home Assistant

### Manuelle

Copiez `custom_components/bouygues_entreprises` dans le dossier `custom_components` de votre configuration, puis redémarrez Home Assistant.

## Configuration

Paramètres → Appareils et services → **Ajouter une intégration** → **Bouygues Telecom Entreprises**, puis saisissez l'identifiant et le mot de passe de l'espace client. Le mot de passe est gardé dans l'entrée de configuration pour que l'intégration se reconnecte quand sa session expire. S'il change, Home Assistant demande le nouveau.

## Entités

| Entité | Unité | Remarques |
| --- | --- | --- |
| Data consommée | Gio (toute unité de taille) | Cycle en cours, remise à zéro à chaque cycle |
| Appels | min | Cycle en cours |
| SMS envoyés | | Cycle en cours |
| Hors forfait | € | Cycle en cours |
| Hors forfait data / appels / SMS | € | Désactivées par défaut |
| Début du cycle, Fin du cycle, Prochaine facture | date | |
| Dernière mise à jour | date | Dernière mise à jour des compteurs par l'espace client (diagnostic) |

L'API ne donne que la consommation, pas l'enveloppe du forfait. Pour une jauge, mettez votre enveloppe comme maximum.

## Avertissement

Ce projet n'est ni affilié à Bouygues Telecom ni approuvé par Bouygues Telecom. « Bouygues Telecom » et l'icône (celle de l'appli officielle « Bouygues Telecom - Entreprises ») sont des marques de leur propriétaire, utilisées seulement pour identifier le service auquel l'intégration se connecte. Voir [NOTICE](NOTICE).

## Licence

[Apache License 2.0](LICENSE)
