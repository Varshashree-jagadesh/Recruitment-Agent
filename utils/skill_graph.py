# Skill graph: maps canonical skills to related/synonym skills
# Used by skill_extractor.py to expand skill matching

skill_graph = {
    # Programming Languages
    "python": ["django", "flask", "fastapi", "pandas", "numpy", "scipy", "pytorch", "tensorflow"],
    "javascript": ["typescript", "node.js", "nodejs", "react", "vue", "angular", "next.js", "express"],
    "typescript": ["javascript", "angular", "react", "next.js"],
    "java": ["spring", "spring boot", "hibernate", "maven", "gradle", "kotlin"],
    "c++": ["c", "embedded systems", "system programming"],
    "c#": [".net", "asp.net", "unity", "blazor"],
    "go": ["golang", "gin", "grpc"],
    "rust": ["systems programming", "wasm"],
    "ruby": ["ruby on rails", "rails"],
    "php": ["laravel", "symfony", "wordpress"],
    "swift": ["ios", "xcode", "swiftui"],
    "kotlin": ["android", "jetpack compose"],
    "scala": ["spark", "akka", "functional programming"],
    "r": ["ggplot2", "tidyverse", "data analysis"],

    # Frontend
    "react": ["redux", "react native", "hooks", "jsx", "next.js"],
    "vue": ["vuex", "nuxt.js"],
    "angular": ["typescript", "rxjs", "ngrx"],
    "html": ["html5", "css", "web development"],
    "css": ["sass", "less", "tailwind", "bootstrap", "styled-components"],

    # Backend
    "node.js": ["express", "fastify", "nest.js"],
    "django": ["python", "rest framework", "celery"],
    "flask": ["python", "rest api", "jinja2"],
    "fastapi": ["python", "pydantic", "async"],
    "spring": ["java", "spring boot", "microservices"],

    # Databases
    "sql": ["mysql", "postgresql", "sqlite", "oracle", "t-sql", "plsql"],
    "postgresql": ["sql", "postgres", "psql"],
    "mysql": ["sql", "mariadb"],
    "mongodb": ["nosql", "mongoose", "atlas"],
    "redis": ["cache", "nosql", "pub/sub"],
    "elasticsearch": ["elk", "kibana", "logstash", "search"],
    "cassandra": ["nosql", "distributed database"],
    "dynamodb": ["aws", "nosql", "serverless"],

    # Cloud & DevOps
    "aws": ["ec2", "s3", "lambda", "ecs", "eks", "cloudformation", "rds", "dynamodb", "sqs", "sns"],
    "azure": ["azure devops", "aks", "azure functions", "cosmos db"],
    "gcp": ["google cloud", "bigquery", "gke", "cloud run", "firebase"],
    "docker": ["containerization", "dockerfile", "docker-compose"],
    "kubernetes": ["k8s", "helm", "docker", "container orchestration"],
    "terraform": ["infrastructure as code", "iac", "ansible", "pulumi"],
    "ci/cd": ["jenkins", "github actions", "gitlab ci", "circleci", "devops"],
    "devops": ["ci/cd", "docker", "kubernetes", "terraform", "ansible"],

    # Data & ML
    "machine learning": ["ml", "scikit-learn", "deep learning", "neural networks", "ai"],
    "deep learning": ["tensorflow", "pytorch", "keras", "neural networks", "cnn", "rnn"],
    "data science": ["python", "r", "statistics", "machine learning", "data analysis"],
    "nlp": ["natural language processing", "bert", "transformers", "spacy", "nltk"],
    "computer vision": ["opencv", "cnn", "image processing", "yolo"],
    "tensorflow": ["deep learning", "keras", "python"],
    "pytorch": ["deep learning", "python", "neural networks"],
    "pandas": ["python", "data analysis", "numpy"],
    "spark": ["big data", "hadoop", "scala", "pyspark"],
    "airflow": ["data pipeline", "etl", "orchestration"],
    "dbt": ["data transformation", "sql", "analytics engineering"],

    # Tools & Practices
    "git": ["github", "gitlab", "bitbucket", "version control"],
    "agile": ["scrum", "kanban", "jira", "sprint planning"],
    "rest api": ["api design", "http", "restful", "openapi", "swagger"],
    "graphql": ["api", "apollo", "rest api"],
    "microservices": ["docker", "kubernetes", "api gateway", "service mesh"],
    "linux": ["unix", "bash", "shell scripting", "ubuntu", "centos"],
    "networking": ["tcp/ip", "dns", "http", "websockets", "vpn"],
    "security": ["oauth", "jwt", "ssl/tls", "penetration testing", "cybersecurity"],

    # Soft Skills
    "leadership": ["team lead", "management", "mentoring", "coaching"],
    "communication": ["presentation", "stakeholder management", "collaboration"],
    "problem solving": ["analytical thinking", "critical thinking", "debugging"],
    "project management": ["pmp", "agile", "scrum", "waterfall", "jira"],
}
