"""The queue for slow work. The API adds jobs, and a worker process runs them:

uv run celery -A ai_service.core.celery_app worker --pool solo --loglevel INFO
"""

from celery import Celery

from ai_service.core.config import get_settings

celery_app = Celery(
    "ai_service",
    broker=get_settings().redis_url.get_secret_value(),
    include=["ai_service.services.ingestion_service"],  # where the tasks are
)

celery_app.conf.update(
    task_ignore_result=True,  # the result is the document's status in Postgres
    task_acks_late=True,  # a job stays in the queue until it is done
    broker_connection_retry_on_startup=True,
    # While Redis is down, an upload fails after seconds instead of waiting.
    task_publish_retry=False,
    broker_transport_options={"socket_connect_timeout": 2},
)
