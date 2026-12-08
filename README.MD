# Hybrid Recommender Microservice

Recommendation microservice for **Sehatra.com**, implementing the design document *"Système de recommandation hybride"*: three engines (**content-based**, **collaborative**, **popularity**) combined by a weighted fusion, with filtering, diversity and a cold-start scenario.

## Architecture

```mermaid
flowchart LR
    BE["Main backend<br/>(videos, users)"] -->|"POST JSON: catalog + interactions + user"| API

    subgraph SVC["Recommender microservice (no database)"]
        API["REST API (DRF)<br/>presentation/"] --> UC["Use cases<br/>application/"]
        UC --> CB["Content-based"]
        UC --> CF["Collaborative"]
        UC --> POP["Popularity"]
        CB --> FUS["Weighted fusion,<br/>filtering, diversity<br/>domain/"]
        CF --> FUS
        POP --> FUS
        UC -. "TextEncoder port" .-> ENC["Sentence Transformers<br/>+ in-memory cache<br/>infrastructure/"]
    end

    FUS -->|"ranked list + scores + reasons"| BE
```

Clean Architecture: the business rules live in a pure-Python `domain/`; Django, DRF and the ML model are replaceable details around it.

| Layer | May import | Must never import |
|---|---|---|
| `domain` | the standard library | Django, DRF, any other layer |
| `application` | `domain` | Django, DRF, `infrastructure`, `presentation` |
| `infrastructure` | `domain` | `application`, `presentation` |
| `presentation` | `application`, `domain`, `container` | `infrastructure` directly |

These rules, and the **absence of any database layer**, are enforced by an automated test (`test_architecture.py`).

## From the design document to the code

| Slide | Content | Where |
|---|---|---|
| 2 | Three engines, one fusion, then filtering and ranking | `domain/fusion.py`, `application/use_cases.py` |
| 3 | Content-based: embeddings, profile weighted by progress and recency, cosine | `domain/engines/content_based.py`, `infrastructure/encoders.py` |
| 3 | Metadata quality control | `domain/quality.py`, `POST /api/v1/catalog/quality/` |
| 4 | Collaborative: item-item, activated above a threshold | `domain/engines/collaborative.py` |
| 5 | Popularity: `2^(-age/half-life)`, Bayesian rating, log then min-max | `domain/engines/popularity.py` |
| 2, 8 | Already seen, access rules, diversity | `domain/filters.py`, `domain/diversity.py` |
| 7 | First-login scenario: 0 / 1 to 4 / 5+ interactions | `domain/fusion.py` (`select_stage`) |
| 8 | Required information | [Data to send](#data-to-send) |
| 8 | Impressions and clicks: avoid fatigue | `domain/fatigue.py` |
| 2 | Lists "Pour vous", "Similaires", "Tendances" | the three recommendation endpoints |

The worked examples of the document (Concert A / B / Film C, P1 / P2 / P3, the 65 vs 60 popularity example) are reproduced as automated tests.

## Project layout

```
src/
├── container.py              # Composition root (injection des dépendances concrètes)
└── recommender/
    ├── __init__.py
    ├── apps.py               # AppConfig Django
    ├── domain/               # Couche métier (cœur, indépendante de Django)
    │   ├── __init__.py
    │   ├── config.py         # PopularityConfig (paramètres tunables)
    │   ├── entities.py       # Interaction, Content (entités)
    │   ├── exceptions.py     # RecommenderError, InvalidConfiguration, NotEnoughDataError
    │   ├── signals.py        # utc, clamp01, age_days, decay, recency_weight, effective_progress
    │   ├── value_objects.py  # Reaction (enum), EngineWeights
    │   └── engines/
    │       ├── __init__.py
    │       └── popularity.py # Algorithme de popularité (collect_stats, raw_score, min_max, popularity_scores, has_activity)
    ├── application/          # Cas d'usage
    │   ├── __init__.py
    │   ├── dto.py            # TrendingRequest (DTO d'entrée)
    │   └── use_cases.py      # GetTrending (orchestration du calcul)
    ├── infrastructure/       # Adaptateurs techniques (vide, pas de BDD)
    │   └── __init__.py
    ├── presentation/         # Couche de présentation (REST)
    │   ├── __init__.py
    │   └── rest/
    │       ├── __init__.py
    │       ├── views.py      # TrendingView, HealthView
    │       ├── serializers.py# Validation d'entrée / serialisation de sortie
    │       ├── urls.py       # Routes REST
    │       └── openapi.py    # Documentation OpenAPI (drf-spectacular)
    └── tests/
        ├── __init__.py
        └── test_popularity.py # 7 tests unitaires du moteur
```