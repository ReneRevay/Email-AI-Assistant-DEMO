# ART-RuleConfigurationImage – realizes AC-InquiryHandlingRulesConfigurationApplication (deployment.yaml, ADR-002)
FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY config/rules.initial.json ./config/rules.initial.json

ENV PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1 \
    TILIA_DATA_DIR=/data \
    TILIA_INITIAL_RULES=/app/config/rules.initial.json \
    TILIA_USERS_FILE=/run/config/users.json

RUN useradd --create-home --uid 1000 tilia && mkdir /data && chown tilia /data
USER tilia
VOLUME /data
EXPOSE 8000
CMD ["uvicorn", "rule_config.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
