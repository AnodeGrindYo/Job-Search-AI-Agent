"""SkillRules — référentiel de règles de détection de compétences.

Adapté depuis AnodeGrindYo/Github-User-Skills-Extractor-For-All-Repos (MIT).
Purement déclaratif : aucune logique d'analyse ici.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple


class SkillRules:
    # ──────────────────────────────────────────────────────────────────────────
    #  Catégories RH (affichage CV)
    # ──────────────────────────────────────────────────────────────────────────
    CATEGORIES: Dict[str, set] = {
        "Langages": {
            "Python", "TypeScript", "JavaScript", "Go", "Java", "C", "C++",
            "C#", "Rust", "Scala", "Kotlin", "PHP", "Ruby", "R",
            "SQL", "NoSQL", "Shell", "Bash", "PowerShell", "HCL",
        },
        "Frameworks & Libs": {
            "Node.js", "Express", "NestJS", "FastAPI", "Django", "Flask",
            "Spring Boot", "Quarkus", "Micronaut", "Gin", "Fiber",
            "React", "Next.js", "Vue", "Nuxt.js", "Angular", "Svelte", "SvelteKit",
            "GraphQL", "gRPC", "OpenAPI",
            "Pandas", "NumPy", "scikit-learn", "PyTorch", "TensorFlow",
            "XGBoost", "LightGBM", "CatBoost",
            "SQLAlchemy", "Alembic", "Prisma", "TypeORM", "Sequelize",
            "Mongoose", "Hibernate", "JPA",
            "Vite", "Webpack", "Rollup", "esbuild", "Turborepo",
        },
        "Data & MLOps": {
            "Jupyter", "MLflow", "Weights & Biases", "Airflow", "Prefect",
            "Dagster", "DVC", "Great Expectations", "dbt",
            "Apache Spark", "Hadoop", "Kafka Streams", "Beam", "Ray",
        },
        "DevOps & Cloud": {
            "Docker", "Docker Compose", "Kubernetes", "Helm", "Kustomize",
            "Terraform", "OpenTofu", "Terragrunt", "Pulumi", "Ansible",
            "Packer", "Nix", "Skaffold", "Tilt",
            "GitHub Actions", "GitLab CI", "Jenkins", "CircleCI",
            "Travis CI", "Azure Pipelines", "ArgoCD", "FluxCD",
            "Vault", "Consul", "Nomad",
            "Prometheus", "Grafana", "Loki", "Tempo", "Jaeger",
            "Zipkin", "OpenTelemetry", "NGINX", "Traefik", "Caddy",
            "Serverless Framework", "AWS SAM", "CDK", "Crossplane",
            "AWS", "GCP", "Azure", "Firebase", "Vercel", "Netlify", "Cloudflare",
        },
        "Bases de données & MQ": {
            "PostgreSQL", "MySQL", "MariaDB", "MongoDB", "Redis", "SQLite",
            "Elasticsearch", "OpenSearch", "Cassandra", "DynamoDB",
            "Snowflake", "BigQuery", "Redshift",
            "RabbitMQ", "Kafka", "NATS", "SQS", "SNS", "Kinesis",
        },
        "Qualité & Tests": {
            "PyTest", "unittest", "tox", "nox", "coverage.py",
            "Jest", "Vitest", "Mocha", "Chai", "Cypress", "Playwright",
            "Prettier", "ESLint", "TSLint", "Stylelint",
            "Black", "Ruff", "isort", "Flake8", "Pylint", "Mypy",
            "Bandit", "Semgrep", "Snyk", "Trivy", "Hadolint", "pre-commit",
        },
        "Build & Outillage": {
            "poetry", "pip-tools", "pipenv", "Conda", "Makefile",
            "Taskfile", "Justfile", "Gradle", "Maven", "Bazel",
            "Yarn", "npm", "pnpm", "Turbo", "Nx",
            "OpenAPI", "Swagger", "Postman", "Hoppscotch",
        },
        "Sécu & Observabilité": {
            "OpenAPI", "Sentry", "OpenTelemetry", "Falco", "Kyverno",
            "OPA", "Sigstore", "Cosign", "Clair",
            "Datadog", "New Relic", "Elastic APM", "Jaeger", "Zipkin",
        },
        "Mobile & Desktop": {
            "React Native", "Expo", "Flutter", "Swift", "SwiftUI",
            "Kotlin Android", "Electron", "Tauri",
        },
        "BI & Viz": {
            "Power BI", "Tableau", "Metabase", "Superset",
            "Plotly", "Matplotlib", "Seaborn", "Altair", "ggplot2",
        },
        "Compétences conceptuelles": {
            "Machine Learning", "Deep Learning", "NLP", "LLM", "GenAI",
            "MLOps", "Data Science", "AI", "DevOps", "CI/CD",
            "Agile", "Scrum", "Git", "SQL",
        },
    }

    # ──────────────────────────────────────────────────────────────────────────
    #  Mappages dépendances Python → skill
    # ──────────────────────────────────────────────────────────────────────────
    PY_DEP_TO_SKILL: Dict[str, str] = {
        # Data & ML
        "pandas": "Pandas", "numpy": "NumPy", "scikit-learn": "scikit-learn",
        "torch": "PyTorch", "pytorch": "PyTorch", "tensorflow": "TensorFlow",
        "keras": "TensorFlow", "xgboost": "XGBoost", "lightgbm": "LightGBM",
        "catboost": "CatBoost", "ray": "Ray",
        # MLOps / orchestration
        "mlflow": "MLflow", "wandb": "Weights & Biases",
        "apache-airflow": "Airflow", "airflow": "Airflow",
        "prefect": "Prefect", "dagster": "Dagster", "dvc": "DVC",
        "great-expectations": "Great Expectations", "ge": "Great Expectations",
        "dbt": "dbt",
        # Data viz (ajoutés directement pour score spécifique, pas seulement conceptuel)
        "matplotlib": "Matplotlib", "seaborn": "Seaborn", "plotly": "Plotly",
        # GenAI / image generation (HuggingFace Diffusers, Stable Diffusion, etc.)
        "diffusers": "GenAI", "accelerate": "GenAI",
        "compel": "GenAI", "invisible-watermark": "GenAI",
        # Web / APIs
        "fastapi": "FastAPI", "uvicorn": "FastAPI", "starlette": "FastAPI",
        "pydantic": "FastAPI", "django": "Django",
        "djangorestframework": "Django", "flask": "Flask",
        "connexion": "OpenAPI", "gunicorn": "Python", "hypercorn": "Python",
        # Data access / ORMs
        "sqlalchemy": "SQLAlchemy", "alembic": "Alembic",
        "psycopg2": "PostgreSQL", "asyncpg": "PostgreSQL",
        "pymysql": "MySQL", "mysqlclient": "MySQL",
        "pymongo": "MongoDB", "redis": "Redis",
        "elasticsearch": "Elasticsearch", "opensearch-py": "OpenSearch",
        "kafka-python": "Kafka", "confluent-kafka": "Kafka",
        "pika": "RabbitMQ",
        # Cloud SDKs
        "boto3": "AWS", "botocore": "AWS", "awscli": "AWS",
        "google-cloud-storage": "GCP", "google-cloud-bigquery": "BigQuery",
        "google-cloud-pubsub": "GCP",
        "azure-storage-blob": "Azure", "azure-identity": "Azure",
        "azure-core": "Azure",
        # Observabilité
        "opentelemetry-api": "OpenTelemetry",
        "opentelemetry-sdk": "OpenTelemetry",
        "sentry-sdk": "Sentry",
        # Tests / Qualité
        "pytest": "PyTest", "pytest-cov": "PyTest", "tox": "tox",
        "nox": "nox", "coverage": "coverage.py",
        "black": "Black", "ruff": "Ruff", "isort": "isort",
        "flake8": "Flake8", "pylint": "Pylint", "mypy": "Mypy",
        "bandit": "Bandit", "semgrep": "Semgrep", "pre-commit": "pre-commit",
        # Tooling / packaging
        "poetry": "poetry", "pip-tools": "pip-tools", "pipenv": "pipenv",
        "conda": "Conda", "setuptools": "Python", "nuitka": "Python",
        "requests": "Python", "httpx": "Python", "aiohttp": "Python",
    }

    # ──────────────────────────────────────────────────────────────────────────
    #  Mappages dépendances JS/TS → skill
    # ──────────────────────────────────────────────────────────────────────────
    JS_DEP_TO_SKILL: Dict[str, str] = {
        "typescript": "TypeScript", "ts-node": "TypeScript", "tsx": "TypeScript",
        "express": "Express", "nestjs": "NestJS", "@nestjs/core": "NestJS",
        "fastify": "Node.js", "hapi": "Node.js",
        "react": "React", "next": "Next.js", "vue": "Vue", "nuxt": "Nuxt.js",
        "@angular/core": "Angular", "@angular/common": "Angular",
        "@angular/router": "Angular", "@angular/forms": "Angular",
        "@angular/platform-browser": "Angular", "@angular/cli": "Angular",
        "svelte": "Svelte",
        "@sveltejs/kit": "SvelteKit",
        "redux": "React", "zustand": "React",
        "react-dom": "React", "react-router": "React", "react-router-dom": "React",
        "react-query": "React", "@tanstack/react-query": "React",
        "prisma": "Prisma", "typeorm": "TypeORM",
        "sequelize": "Sequelize", "mongoose": "Mongoose",
        "vite": "Vite", "webpack": "Webpack", "rollup": "Rollup",
        "esbuild": "esbuild", "turbo": "Turborepo",
        "@nrwl/workspace": "Nx", "nx": "Nx",
        "jest": "Jest", "vitest": "Vitest", "mocha": "Mocha", "chai": "Chai",
        "cypress": "Cypress", "playwright": "Playwright",
        "prettier": "Prettier", "eslint": "ESLint",
        "stylelint": "Stylelint", "lint-staged": "pre-commit",
        "opentelemetry-api": "OpenTelemetry",
        "@sentry/browser": "Sentry", "@sentry/node": "Sentry",
        "@sentry/react": "Sentry",
        "aws-sdk": "AWS", "@aws-sdk/client-s3": "AWS",
        "@aws-sdk/client-dynamodb": "AWS", "@aws-cdk/core": "CDK",
        "aws-cdk": "CDK", "firebase": "Firebase",
        "firebase-admin": "Firebase",
        "@google-cloud/storage": "GCP", "@google-cloud/pubsub": "GCP",
        "@azure/identity": "Azure", "@azure/storage-blob": "Azure",
        "graphql": "GraphQL", "apollo-server": "GraphQL",
        "@apollo/server": "GraphQL", "apollo-client": "GraphQL",
        "@graphql-codegen/cli": "GraphQL",
        "swagger-ui-express": "OpenAPI", "swagger-jsdoc": "OpenAPI",
        "redocly": "OpenAPI",
        "serverless": "Serverless Framework",
        "@serverless/cli": "Serverless Framework",
        "socket.io": "Node.js", "kafkajs": "Kafka",
        "amqplib": "RabbitMQ", "nats": "NATS",
    }

    # ──────────────────────────────────────────────────────────────────────────
    #  Indices par fichiers → skill  (regex, skill, poids)
    # ──────────────────────────────────────────────────────────────────────────
    FILE_HINTS: List[Tuple[str, str, float]] = [
        # Containers & orchestration
        (r"(^|/)Dockerfile$",                          "Docker",         2.0),
        (r"(^|/)dockerfiles?/.*",                      "Docker",         1.6),
        (r"(^|/)docker-compose(\.[a-zA-Z0-9_-]+)?\.ya?ml$", "Docker Compose", 2.0),
        (r"(^|/)(compose|docker)\.ya?ml$",             "Docker Compose", 1.8),
        # Kubernetes
        (r"(^|/)\.?kubernetes/.*\.ya?ml$",             "Kubernetes",     2.0),
        (r"\.(k8s|kubernetes)\.ya?ml$",                "Kubernetes",     1.6),
        (r"(^|/)k8s/.+\.ya?ml$",                      "Kubernetes",     2.0),
        (r"(^|/)manifests?/.+\.ya?ml$",                "Kubernetes",     1.6),
        (r"(^|/)kustomization\.ya?ml$",                "Kustomize",      1.8),
        (r"(^|[\\/])charts([\\/].+)?[\\/]Chart\.ya?ml$", "Helm",         2.0),
        (r"(^|/)charts/.*/values\.ya?ml$",             "Helm",           1.6),
        (r"(^|/)skaffold\.ya?ml$",                     "Skaffold",       1.6),
        (r"(^|/)Tiltfile$",                            "Tilt",           1.4),
        # IaC
        (r"\.(tf|tfvars)$",                            "Terraform",      2.0),
        (r"(^|/)tofu\.(tf|tfvars)$",                   "OpenTofu",       1.8),
        (r"(^|/)terragrunt\.hcl$",                     "Terragrunt",     1.8),
        (r"\.(bicep)$",                                "Azure",          1.6),
        (r"(^|/)pulumi\.(ya?ml|json|ts|py|go)$",       "Pulumi",         1.6),
        (r"(^|/)crossplane/.+\.ya?ml$",                "Crossplane",     1.6),
        # CI/CD
        (r"(^|/)\.github/workflows/.*\.ya?ml$",        "GitHub Actions", 2.2),
        (r"(^|/)Jenkinsfile$",                         "Jenkins",        2.1),
        (r"(^|/)\.gitlab-ci\.ya?ml$",                  "GitLab CI",      2.1),
        (r"(^|/)\.circleci/config\.ya?ml$",            "CircleCI",       2.0),
        (r"(^|/)\.travis\.ya?ml$",                     "Travis CI",      1.6),
        (r"(^|/)azure-pipelines\.ya?ml$",              "Azure Pipelines",2.0),
        (r"(^|/)argocd/.+\.ya?ml$",                    "ArgoCD",         1.8),
        (r"(^|/)\.flux/.+\.ya?ml$",                    "FluxCD",         1.8),
        # Security / Lint / Policy
        (r"(^|/)\.pre-commit-config\.ya?ml$",          "pre-commit",     1.0),
        (r"(^|/)\.bandit$",                            "Bandit",         1.0),
        (r"(^|/)semgrep\.ya?ml$",                      "Semgrep",        1.0),
        (r"(^|/)\.hadolint\.ya?ml$",                   "Hadolint",       1.0),
        (r"(^|/)\.tflint\.hcl$",                       "Terraform",      0.8),
        (r"(^|/)\.opa/.*",                             "OPA",            1.0),
        (r"(^|/)kyverno/.+\.ya?ml$",                   "Kyverno",        1.0),
        # JS/TS linting config files
        (r"(^|/)\.eslintrc(\.(js|ts|cjs|json|ya?ml))?$", "ESLint",      1.6),
        (r"(^|/)eslint\.config\.(js|ts|mjs|cjs)$",     "ESLint",         1.6),
        (r"(^|/)\.prettierrc(\..*)?$",                 "Prettier",       1.2),
        (r"(^|/)prettier\.config\.(js|ts|mjs|cjs)$",   "Prettier",       1.2),
        (r"(^|/)stylelint\.config\.(js|ts|mjs|cjs)$",  "Stylelint",      1.2),
        (r"(^|/)\.stylelintrc(\..*)?$",                "Stylelint",      1.2),
        # Python linting / test config files
        (r"(^|/)\.flake8$",                            "Flake8",         1.6),
        (r"(^|/)mypy\.ini$",                           "Mypy",           1.6),
        (r"(^|/)\.mypy\.ini$",                         "Mypy",           1.6),
        (r"(^|/)\.coveragerc$",                        "coverage.py",    1.6),
        (r"(^|/)pytest\.ini$",                         "PyTest",         1.4),
        (r"(^|/)conftest\.py$",                        "PyTest",         1.2),
        (r"(^|/)\.isort\.cfg$",                        "isort",          1.2),
        (r"(^|/)\.pylintrc$",                          "Pylint",         1.4),
        # Observability
        (r"(^|/)otel-collector\.ya?ml$",               "OpenTelemetry",  1.4),
        (r"(^|/)prometheus(\.ya?ml|/.*\.ya?ml)$",      "Prometheus",     1.2),
        (r"(^|/)grafana/.*\.(json|ya?ml)$",            "Grafana",        1.2),
        (r"(^|/)loki\.ya?ml$",                         "Loki",           1.0),
        (r"(^|/)tempo\.ya?ml$",                        "Tempo",          1.0),
        # REST / API / Docs
        (r"(^|/)openapi(\.ya?ml|\.json)$",             "OpenAPI",        1.2),
        (r"(^|/)swagger\.(ya?ml|json)$",               "OpenAPI",        1.0),
        # Make & tasks
        (r"(^|/)Makefile$",                            "Makefile",       1.0),
        (r"(^|/)Taskfile\.ya?ml$",                     "Taskfile",       1.0),
        (r"(^|/)Justfile$",                            "Justfile",       1.0),
        # Python packaging / env
        (r"(^|/)requirements(\..+)?\.txt$",            "Python",         0.0),
        (r"(^|/)pyproject\.toml$",                     "Python",         0.5),
        (r"(^|/)Pipfile(\.lock)?$",                    "Python",         0.3),
        (r"(^|/)environment\.ya?ml$",                  "Conda",          1.2),
        (r"(^|/)setup\.(cfg|py)$",                     "Python",         0.3),
        (r"(^|/)noxfile\.py$",                         "nox",            1.0),
        (r"(^|/)tox\.ini$",                            "tox",            1.0),
        # JS/TS packaging
        (r"(^|/)package\.json$",                       "Node.js",        0.4),
        (r"(^|/)package-lock\.json$",                  "Node.js",        0.4),
        (r"(^|/)yarn\.lock$",                          "Node.js",        0.4),
        (r"(^|/)pnpm-lock\.ya?ml$",                    "Node.js",        0.4),
        (r"(^|/)tsconfig\.(json|base\.json)$",         "TypeScript",     0.9),
        # Java / JVM
        (r"(^|/)pom\.xml$",                            "Java",           1.5),
        (r"(^|/)build\.gradle(\.kts)?$",               "Java",           1.2),
        (r"(^|/)settings\.gradle(\.kts)?$",            "Java",           0.8),
        # Go / Rust / C / C++
        (r"(^|/)go\.mod$",                             "Go",             1.5),
        (r"(^|/)go\.sum$",                             "Go",             0.8),
        (r"(^|/)Cargo\.toml$",                         "Rust",           1.5),
        (r"(^|/)Cargo\.lock$",                         "Rust",           0.8),
        (r"(^|/)CMakeLists\.txt$",                     "C++",            1.0),
        # Databases / BI
        (r"\.(sql|db|sqlite)$",                        "SQL",            0.8),
        (r"(^|/)(schema|migrations?)/.*\.(sql|ya?ml)$","SQL",            0.8),
        (r"(^|/)dbt_project\.ya?ml$",                  "dbt",            1.2),
        (r"(^|/)models/.+\.sql$",                      "dbt",            1.0),
        # Shell
        (r"\.(sh|bash)$",                              "Shell",          0.8),
        (r"(^|/)scripts?/.*\.(sh|bash)$",              "Shell",          0.9),
        # Mobile / Desktop
        (r"(^|/)app\.json$",                           "React Native",   0.8),
        (r"(^|/)app\.config\.(js|ts)$",                "Expo",           0.9),
        (r"(^|/)pubspec\.ya?ml$",                      "Flutter",        1.2),
        (r"(^|/)package\.swift$",                      "Swift",          1.0),
        # Cloud vendor specifics
        (r"(^|/)template\.yaml$",                      "AWS SAM",        1.4),
        (r"(^|/)serverless\.ya?ml$",                   "Serverless Framework", 1.6),
        (r"(^|/)cdk\.json$",                           "CDK",            1.2),
        (r"(^|/)cloudbuild\.ya?ml$",                   "GCP",            1.4),
        (r"(^|/)app\.yaml$",                           "GCP",            1.0),
        (r"(^|/)firebase\.(json|rc)$",                 "Firebase",       1.2),
        # Edge / Hosting
        (r"(^|/)vercel\.json$",                        "Vercel",         1.0),
        (r"(^|/)netlify\.toml$",                       "Netlify",        1.0),
        (r"(^|/)wrangler\.toml$",                      "Cloudflare",     1.0),
        # JS Frameworks (config files)
        (r"(^|/)angular\.json$",                       "Angular",        2.0),
        (r"(^|/)next\.config\.(js|ts|mjs|cjs)$",       "Next.js",        1.8),
        (r"(^|/)nuxt\.config\.(js|ts|mjs)$",           "Nuxt.js",        1.8),
        (r"(^|/)svelte\.config\.(js|ts|mjs)$",         "Svelte",         1.6),
        (r"(^|/)astro\.config\.(js|ts|mjs)$",          "Node.js",        1.2),
    ]

    # ──────────────────────────────────────────────────────────────────────────
    #  Topics GitHub → compétence  (canal 5)
    # ──────────────────────────────────────────────────────────────────────────
    TOPIC_TO_SKILL: Dict[str, str] = {
        # Data Science & ML
        "machine-learning":          "Machine Learning",
        "ml":                        "Machine Learning",
        "deep-learning":             "Deep Learning",
        "neural-network":            "Deep Learning",
        "neural-networks":           "Deep Learning",
        "computer-vision":           "Deep Learning",
        "image-segmentation":        "Deep Learning",
        "object-detection":          "Deep Learning",
        "diffusion-models":          "Deep Learning",
        "reinforcement-learning":    "Machine Learning",
        "nlp":                       "NLP",
        "natural-language-processing": "NLP",
        "transformer":               "NLP",
        "bert":                      "NLP",
        "text-classification":       "NLP",
        "data-science":              "Data Science",
        "datascience":               "Data Science",
        "data-analysis":             "Data Science",
        "ai":                        "AI",
        "artificial-intelligence":   "AI",
        "llm":                       "LLM",
        "large-language-model":      "LLM",
        "large-language-models":     "LLM",
        "genai":                     "GenAI",
        "generative-ai":             "GenAI",
        "generative-model":          "GenAI",
        # Stable Diffusion / image generation (personnes qui font de la GenAI sans le dire)
        "stable-diffusion":          "GenAI",
        "stablediffusion":           "GenAI",
        "text-to-image":             "GenAI",
        "image-generation":          "GenAI",
        "image-synthesis":           "GenAI",
        "dall-e":                    "GenAI",
        "dalle":                     "GenAI",
        "midjourney":                "GenAI",
        "controlnet":                "GenAI",
        "lora":                      "GenAI",
        "dreambooth":                "GenAI",
        "inpainting":                "GenAI",
        "img2img":                   "GenAI",
        # LLM topics supplémentaires
        "gpt":                       "LLM",
        "gpt-4":                     "LLM",
        "chatgpt":                   "LLM",
        "rag":                       "LLM",
        "retrieval-augmented-generation": "LLM",
        "chatbot":                   "LLM",
        "llama":                     "LLM",
        "mistral":                   "LLM",
        "mlops":                     "MLOps",
        # DevOps & Cloud
        "devops":                    "DevOps",
        "ci-cd":                     "CI/CD",
        "cicd":                      "CI/CD",
        "kubernetes":                "Kubernetes",
        "k8s":                       "Kubernetes",
        "kafka":                     "Kafka",
        "gcp":                       "GCP",
        "google-cloud":              "GCP",
        "postgresql":                "PostgreSQL",
        "postgres":                  "PostgreSQL",
        "sql":                       "SQL",
        # Méthodes
        "agile":                     "Agile",
        "scrum":                     "Scrum",
        "git":                       "Git",
        # Langages
        "golang":                    "Go",
        "r":                         "R",
        # Data Science supplémentaires (formation / diplôme)
        "data-visualization":        "Data Science",
        "data-viz":                  "Data Science",
        "statistics":                "Data Science",
        "statistical-analysis":      "Data Science",
        "exploratory-data-analysis": "Data Science",
        "eda":                       "Data Science",
        "feature-engineering":       "Machine Learning",
        "classification":            "Machine Learning",
        "regression":                "Machine Learning",
        "clustering":                "Machine Learning",
    }

    # ──────────────────────────────────────────────────────────────────────────
    #  Keywords dans nom/description du repo → compétence  (canal 6)
    # ──────────────────────────────────────────────────────────────────────────
    REPO_KEYWORD_SKILLS: List[Tuple[str, str, float]] = [
        (r"\bdevops\b",               "DevOps",          2.5),
        (r"\bmachine.?learning\b",    "Machine Learning", 1.0),
        (r"\bdeep.?learning\b",       "Deep Learning",   1.0),
        (r"\b(nlp|natural.language)\b", "NLP",           1.0),
        (r"\bllm\b",                  "LLM",             1.0),
        (r"\bgen.?ai\b",              "GenAI",           1.0),
        (r"\bmlops\b",                "MLOps",           1.0),        # Stable Diffusion / image generation (détection intelligente GenAI)
        (r"\bstable.diffusion\b",      "GenAI",           2.0),
        (r"\bstablediffusion\b",       "GenAI",           2.0),
        (r"\bdiffusion.model\b",       "GenAI",           1.5),
        (r"\btext.to.image\b",         "GenAI",           1.5),
        (r"\bimage.gen(eration)?\b",   "GenAI",           1.2),
        (r"\bdall.?e\b",               "GenAI",           1.5),
        (r"\bcontrolnet\b",            "GenAI",           1.5),
        (r"\bdreambooth\b",            "GenAI",           1.5),
        (r"\binpainting\b",            "GenAI",           1.2),
        (r"\bgenerative.ai\b",         "GenAI",           1.5),
        (r"\b(gpt.?4?|chatgpt)\b",     "LLM",             1.0),
        (r"\b(rag|retrieval.augmented)\b", "LLM",         1.0),        (r"\b(kubernetes|k8s)\b",     "Kubernetes",      1.0),
        (r"\bkafka\b",                "Kafka",           1.0),
        (r"\bai.?agent",              "AI",              0.6),
        (r"\bscrum\b",                "Scrum",           1.0),
        (r"\bagile\b",                "Agile",           1.0),
        (r"\bdata.?sciences?\b",       "Data Science",    1.0),
        (r"\bdata.?analys",            "Data Science",    0.8),   # analysis, analytics
        (r"\bstatistics?\b",           "Data Science",    0.8),
        (r"\beda\b",                   "Data Science",    0.8),   # exploratory data analysis
        (r"\bci.?cd\b",               "CI/CD",           1.0),
        (r"\breinforcement.?learning\b", "Machine Learning", 0.8),
        (r"\bcomputer.?vision\b",     "Deep Learning",   0.8),
        (r"\bneural.?networks?\b",    "Deep Learning",   0.8),
        (r"\bfeature.?engineering\b", "Machine Learning", 0.8),
        (r"\b(classification|regression|clustering)\b", "Machine Learning", 0.6),
        (r"\bdiffusion\b",            "Deep Learning",   0.6),
    ]

    # ──────────────────────────────────────────────────────────────────────────
    #  Dépendances Python → compétences CONCEPTUELLES  (canal 3 additionnel)
    # ──────────────────────────────────────────────────────────────────────────
    PY_DEP_CONCEPTUAL: Dict[str, str] = {
        # Machine Learning
        "scikit-learn":              "Machine Learning",
        "sklearn":                   "Machine Learning",
        "xgboost":                   "Machine Learning",
        "lightgbm":                  "Machine Learning",
        "catboost":                  "Machine Learning",
        "statsmodels":               "Machine Learning",
        # Deep Learning
        "torch":                     "Deep Learning",
        "pytorch":                   "Deep Learning",
        "tensorflow":                "Deep Learning",
        "keras":                     "Deep Learning",
        "jax":                       "Deep Learning",
        "flax":                      "Deep Learning",
        # NLP
        "transformers":              "NLP",
        "nltk":                      "NLP",
        "spacy":                     "NLP",
        "gensim":                    "NLP",
        "sentence-transformers":     "NLP",
        "tokenizers":                "NLP",
        "langdetect":                "NLP",
        # LLM / GenAI
        "openai":                    "LLM",
        "langchain":                 "LLM",
        "langchain-core":            "LLM",
        "langchain-community":       "LLM",
        "llama-cpp-python":          "LLM",
        "groq":                      "LLM",
        "anthropic":                 "LLM",
        "litellm":                   "LLM",
        "tiktoken":                  "LLM",
        "chromadb":                  "LLM",
        "faiss-cpu":                 "LLM",
        "faiss-gpu":                 "LLM",
        # GenAI / image generation
        "diffusers":                 "GenAI",
        "accelerate":                "GenAI",
        "safetensors":               "GenAI",
        "controlnet-aux":            "GenAI",
        "peft":                      "GenAI",
        # MLOps
        "mlflow":                    "MLOps",
        "dvc":                       "MLOps",
        "wandb":                     "MLOps",
        "apache-airflow":            "MLOps",
        "prefect":                   "MLOps",
        "bentoml":                   "MLOps",
        # Data Science générique
        "pandas":                    "Data Science",
        "numpy":                     "Data Science",
        "matplotlib":                "Data Science",
        "seaborn":                   "Data Science",
        "plotly":                    "Data Science",
        "scipy":                     "Data Science",
        "jupyter":                   "Data Science",
        # Cloud GCP
        "google-cloud-bigquery":     "GCP",
        "google-cloud-storage":      "GCP",
        "google-cloud-aiplatform":   "GCP",
    }

    # ──────────────────────────────────────────────────────────────────────────
    #  Imports Python dans notebooks → librairies/frameworks spécifiques (canal 7)
    # ──────────────────────────────────────────────────────────────────────────
    NOTEBOOK_IMPORT_TO_LIBRARY: Dict[str, str] = {
        # Data Science librairies
        "pandas":          "Pandas",
        "numpy":           "NumPy",
        "scipy":           "NumPy",          # scipy → NumPy ecosys
        "matplotlib":      "Matplotlib",
        "seaborn":         "Seaborn",
        "plotly":          "Plotly",
        # ML / DL librairies
        "sklearn":         "scikit-learn",
        "xgboost":         "XGBoost",
        "lightgbm":        "LightGBM",
        "catboost":        "CatBoost",
        "torch":           "PyTorch",
        "tensorflow":      "TensorFlow",
        "keras":           "TensorFlow",
        "jax":             "TensorFlow",     # JAX adjacent
        "cv2":             "TensorFlow",     # OpenCV souvent avec TF/PT
        # NLP
        "transformers":    "NLP",
        "nltk":            "NLP",
        "spacy":           "NLP",
        # GenAI / diffusion (Stable Diffusion, DALL-E, etc.)
        "diffusers":       "GenAI",
        "accelerate":      "GenAI",
        "controlnet":      "GenAI",
        # Web / APIs
        "flask":           "Flask",
        "fastapi":         "FastAPI",
        "django":          "Django",
        # LLM
        "openai":          "LLM",
        "langchain":       "LLM",
        "anthropic":       "LLM",
        "groq":            "LLM",
        # MLOps
        "mlflow":          "MLflow",
        "wandb":           "Weights & Biases",
        # Data access
        "psycopg2":        "PostgreSQL",
        "sqlalchemy":      "SQLAlchemy",
        "pymongo":         "MongoDB",
        "redis":           "Redis",
        # Cloud
        "boto3":           "AWS",
        "pyspark":         "Apache Spark",
    }

    # ──────────────────────────────────────────────────────────────────────────
    #  Imports Python dans notebooks → compétences conceptuelles  (canal 7)
    # ──────────────────────────────────────────────────────────────────────────
    NOTEBOOK_IMPORT_TO_SKILL: Dict[str, str] = {
        "sklearn":           "Machine Learning",
        "xgboost":           "Machine Learning",
        "lightgbm":          "Machine Learning",
        "torch":             "Deep Learning",
        "tensorflow":        "Deep Learning",
        "keras":             "Deep Learning",
        "jax":               "Deep Learning",
        "cv2":               "Deep Learning",
        "mediapipe":         "Deep Learning",
        # GenAI / diffusion (détection intelligente : personnes qui font SD sans le dire)
        "diffusers":         "GenAI",
        "accelerate":        "GenAI",
        # NLP
        "transformers":      "NLP",
        "nltk":              "NLP",
        "spacy":             "NLP",
        "gensim":            "NLP",
        # LLM
        "openai":            "LLM",
        "langchain":         "LLM",
        # MLOps
        "mlflow":            "MLOps",
        "wandb":             "MLOps",
        # Data Science
        "pandas":            "Data Science",
        "numpy":             "Data Science",
        "matplotlib":        "Data Science",
        "seaborn":           "Data Science",
        "plotly":            "Data Science",
        "scipy":             "Data Science",
        # Data access
        "psycopg2":          "PostgreSQL",
        "sqlalchemy":        "SQL",
        "boto3":             "AWS",
        "kafka":             "Kafka",
        "pyspark":           "Apache Spark",
        "google.cloud":      "GCP",
    }

    # ──────────────────────────────────────────────────────────────────────────
    #  Canal 8 — patterns README (prose)
    #  Format : (pattern_regex, skill, base_weight)
    #  base_weight est multiplié par mult × 0.7 dans _canal_readme()
    # ──────────────────────────────────────────────────────────────────────────
    README_SKILL_PATTERNS: List[Tuple[str, str, float]] = [
        # ── ML / DL frameworks ────────────────────────────────────────────────
        (r"\btensorflow\b",                 "TensorFlow",       1.0),
        (r"\bkeras\b",                      "TensorFlow",       0.9),
        (r"\btf\.keras\b",                  "TensorFlow",       1.0),
        (r"\bpytorch\b",                    "PyTorch",          1.0),
        (r"\btorch\b",                      "PyTorch",          0.8),
        (r"\bjax\b",                        "Deep Learning",    0.8),
        (r"\bscikit.?learn\b",              "Machine Learning", 0.9),
        (r"\bxgboost\b",                    "Machine Learning", 0.9),
        (r"\blightgbm\b",                   "Machine Learning", 0.9),
        (r"\bcatboost\b",                   "Machine Learning", 0.8),
        # ── Concepts ML ───────────────────────────────────────────────────────
        (r"\bdeep\s+learning\b",            "Deep Learning",    0.8),
        (r"\bmachine\s+learning\b",         "Machine Learning", 0.7),
        (r"\breinforcement\s+learning\b",   "Deep Learning",    0.9),
        (r"\btransfer\s+learning\b",        "Deep Learning",    0.9),
        (r"\bcomputer\s+vision\b",          "Computer Vision",  0.9),
        (r"\bobject\s+detection\b",         "Computer Vision",  0.9),
        (r"\bimage\s+(classification|segmentation|recognition)\b", "Computer Vision", 0.9),
        (r"\bnatural\s+language\s+processing\b", "NLP",         0.9),
        (r"\bnlp\b",                        "NLP",              0.8),
        (r"\bsentiment\s+analysis\b",       "NLP",              0.8),
        (r"\bnamed\s+entity\s+recognition\b", "NLP",           0.9),
        (r"\blarge\s+language\s+model\b",   "LLM",             1.0),
        (r"\bllm\b",                        "LLM",             0.9),
        (r"\bgenerative\s+ai\b",            "GenAI",           1.0),
        (r"\brag\b",                        "LLM",             0.9),
        (r"\bfine.?tun(ing|ed?)\b",         "LLM",             0.8),
        # ── MLOps & data engineering ──────────────────────────────────────────
        (r"\bmlflow\b",                     "MLOps",           1.0),
        (r"\bdvc\b",                        "MLOps",           0.9),
        (r"\bweights\s*&\s*biases\b",       "MLOps",           0.9),
        (r"\bwandb\b",                      "MLOps",           0.9),
        (r"\bairflow\b",                    "Data Engineering", 1.0),
        (r"\bapache\s+airflow\b",           "Data Engineering", 1.0),
        (r"\bprefect\b",                    "Data Engineering", 0.9),
        (r"\bpyspark\b",                    "Apache Spark",    1.0),
        (r"\bapache\s+spark\b",             "Apache Spark",    1.0),
        (r"\bdbt\b",                        "Data Engineering", 0.8),
        (r"\bkafka\b",                      "Kafka",           0.9),
        # ── Data science tools ────────────────────────────────────────────────
        (r"\bpandas\b",                     "Data Science",    0.8),
        (r"\bnumpy\b",                      "Data Science",    0.7),
        (r"\bmatplotlib\b",                 "Data Visualization", 0.8),
        (r"\bseaborn\b",                    "Data Visualization", 0.8),
        (r"\bplotly\b",                     "Data Visualization", 0.8),
        (r"\bjupyter\b",                    "Jupyter",         0.7),
        # ── Cloud providers ───────────────────────────────────────────────────
        (r"\bamazon\s+web\s+services\b",    "AWS",             0.9),
        (r"\baws\b",                        "AWS",             0.7),
        (r"\bs3\s+bucket\b",                "AWS",             0.8),
        (r"\blambda\s+function\b",          "AWS",             0.8),
        (r"\bgoogle\s+cloud\b",             "GCP",             0.9),
        (r"\bgcp\b",                        "GCP",             0.8),
        (r"\bmicrosoft\s+azure\b",          "Azure",           0.9),
        (r"\bazure\b",                      "Azure",           0.7),
        # ── DevOps / infra ────────────────────────────────────────────────────
        (r"\bdocker\b",                     "Docker",          0.8),
        (r"\bkubernetes\b",                 "Kubernetes",      0.9),
        (r"\bk8s\b",                        "Kubernetes",      0.9),
        (r"\bterraform\b",                  "Terraform",       0.9),
        (r"\bgithub\s+actions\b",           "CI/CD",           0.9),
        (r"\bgitlab\s+ci\b",                "CI/CD",           0.9),
        (r"\bjenkins\b",                    "CI/CD",           0.8),
        (r"\bci[/ ]?cd\b",                  "CI/CD",           0.7),
        # ── Web frameworks ────────────────────────────────────────────────────
        (r"\bfastapi\b",                    "FastAPI",         1.0),
        (r"\bflask\b",                      "Flask",           0.9),
        (r"\bdjango\b",                     "Django",          0.9),
        (r"\breact\b",                      "React",           0.8),
        (r"\bvue\.?js\b",                   "Vue.js",          0.8),
        (r"\bangular\b",                    "Angular",         0.8),
        (r"\bnext\.?js\b",                  "Next.js",         0.9),
        (r"\bnode\.?js\b",                  "Node.js",         0.8),
        # ── Databases ─────────────────────────────────────────────────────────
        (r"\bpostgresql\b",                 "PostgreSQL",      0.9),
        (r"\bmysql\b",                      "SQL",             0.8),
        (r"\bmongodb\b",                    "MongoDB",         0.9),
        (r"\bredis\b",                      "Redis",           0.9),
        (r"\belasticsearch\b",              "Elasticsearch",   0.9),
        # ── LLM tooling ───────────────────────────────────────────────────────
        (r"\blangchain\b",                  "LLM",             1.0),
        (r"\bllama\.?index\b",              "LLM",             1.0),
        (r"\bopenai\b",                     "LLM",             0.8),
        (r"\bhugging\s*face\b",             "NLP",             0.9),
        (r"\bdiffusers\b",                  "GenAI",           1.0),
        (r"\bstable\s+diffusion\b",         "GenAI",           1.0),
    ]

    # ──────────────────────────────────────────────────────────────────────────
    #  Règles de co-occurrence inter-compétences
    #  Structure : (frozenset_prérequis, skill_cible, multiplicateur)
    #  Appliqué en post-traitement dans miner._format_results()
    #  Ne crée jamais de skill absent — boost uniquement si le skill cible existe déjà
    # ──────────────────────────────────────────────────────────────────────────
    CO_OCCURRENCE_BOOST: List[tuple] = [
        # Infrastructure / DevOps
        (frozenset({"Docker", "Kubernetes"}),         "DevOps",           1.5),
        (frozenset({"Docker", "CI/CD"}),               "DevOps",           1.3),
        (frozenset({"Terraform", "Docker"}),           "DevOps",           1.3),
        # Machine Learning / Deep Learning
        (frozenset({"PyTorch", "Deep Learning"}),     "Machine Learning",  1.3),
        (frozenset({"TensorFlow", "Deep Learning"}),  "Machine Learning",  1.3),
        (frozenset({"scikit-learn", "Pandas"}),        "Machine Learning",  1.2),
        (frozenset({"PyTorch", "Transformers"}),       "Deep Learning",     1.4),
        (frozenset({"Diffusers", "PyTorch"}),          "Deep Learning",     1.3),
        # Data
        (frozenset({"Pandas", "Matplotlib"}),          "Data Analysis",     1.3),
        (frozenset({"Pandas", "Jupyter"}),             "Data Analysis",     1.2),
        # Backend
        (frozenset({"FastAPI", "SQLAlchemy"}),         "Backend",           1.4),
        (frozenset({"FastAPI", "PostgreSQL"}),         "Backend",           1.3),
        (frozenset({"Django", "PostgreSQL"}),          "Backend",           1.3),
        # Frontend
        (frozenset({"React", "TypeScript"}),           "Frontend",          1.4),
        (frozenset({"Next.js", "TypeScript"}),         "Frontend",          1.4),
        (frozenset({"Vue.js", "TypeScript"}),          "Frontend",          1.3),
        # Sécurité / Cloud
        (frozenset({"AWS", "Terraform"}),              "Cloud",             1.3),
        (frozenset({"Azure", "Terraform"}),            "Cloud",             1.3),
        (frozenset({"LLM", "RAG"}),                    "LLM",               1.4),
    ]

    # ──────────────────────────────────────────────────────────────────────────
    #  Normalisation des noms de langages GitHub → compétence
    # ──────────────────────────────────────────────────────────────────────────
    @staticmethod
    def map_language(name: str) -> Optional[str]:
        mapping: Dict[str, Optional[str]] = {
            "Python": "Python", "JavaScript": "JavaScript",
            "TypeScript": "TypeScript", "Go": "Go", "Rust": "Rust",
            "C": "C", "C++": "C++", "C#": "C#", "Java": "Java",
            "Scala": "Scala", "Kotlin": "Kotlin", "PHP": "PHP",
            "Ruby": "Ruby", "R": "R", "Shell": "Shell",
            "PowerShell": "PowerShell", "Bash": "Shell",
            "Jupyter Notebook": "Jupyter",
            "HTML": "HTML", "CSS": "CSS", "SCSS": "CSS", "Less": "CSS",
            "SQLPL": "SQL", "PLpgSQL": "SQL", "PLSQL": "SQL", "TSQL": "SQL",
            "HCL": "HCL", "Nix": "Nix",
            "Makefile": "Makefile", "CMake": "C++", "Dockerfile": "Docker",
            "TeX": None, "Markdown": None, "MDX": None,
        }
        return mapping.get(name, None)
