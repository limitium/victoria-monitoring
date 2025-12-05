import os
import time
import logging
import random
import requests
from fastapi import FastAPI, Request
from prometheus_client import make_asgi_app, Counter, Histogram
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from pythonjsonlogger import jsonlogger

# Configuration
SERVICE_NAME = os.getenv("SERVICE_NAME", "unknown-service")
OTEL_EXPORTER_OTLP_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://host.docker.internal:10429")
TARGET_SERVICE_URL = os.getenv("TARGET_SERVICE_URL")
ERROR_RATE = float(os.getenv("ERROR_RATE", "0.1"))

# Logging Setup
class TraceContextFilter(logging.Filter):
    def filter(self, record):
        span = trace.get_current_span()
        if span == trace.NonRecordingSpan(None):
            record.trace_id = ""
            record.span_id = ""
        else:
            ctx = span.get_span_context()
            record.trace_id = format(ctx.trace_id, '032x')
            record.span_id = format(ctx.span_id, '016x')
        return True

class CustomJsonFormatter(jsonlogger.JsonFormatter):
    def process_log_record(self, log_record):
        log_record['_msg'] = log_record.pop('message', None)
        log_record['level'] = log_record.pop('levelname', None)
        return super().process_log_record(log_record)

logger = logging.getLogger()
logHandler = logging.StreamHandler()
formatter = CustomJsonFormatter('%(asctime)s %(levelname)s %(message)s %(service)s %(trace_id)s %(span_id)s')
logHandler.setFormatter(formatter)
logger.addHandler(logHandler)
logger.addFilter(TraceContextFilter())
logger.setLevel(logging.INFO)

# Configure Uvicorn loggers to use the same JSON formatter
for logger_name in ["uvicorn", "uvicorn.access", "uvicorn.error"]:
    log = logging.getLogger(logger_name)
    log.handlers = [logHandler]
    log.propagate = False

# OpenTelemetry Setup
resource = Resource(attributes={"service.name": SERVICE_NAME})
trace.set_tracer_provider(TracerProvider(resource=resource))
otlp_exporter = OTLPSpanExporter(endpoint=OTEL_EXPORTER_OTLP_ENDPOINT, insecure=True)
trace.get_tracer_provider().add_span_processor(BatchSpanProcessor(otlp_exporter))

app = FastAPI()
FastAPIInstrumentor.instrument_app(app)
RequestsInstrumentor().instrument()

# Metrics
REQUEST_COUNT = Counter("app_requests_total", "Total requests", ["method", "endpoint", "service"])
REQUEST_LATENCY = Histogram("app_request_latency_seconds", "Request latency", ["service"])

# Prometheus Metrics Endpoint
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    REQUEST_LATENCY.labels(service=SERVICE_NAME).observe(process_time)
    REQUEST_COUNT.labels(method=request.method, endpoint=request.url.path, service=SERVICE_NAME).inc()
    return response

@app.get("/")
def read_root():
    logger.info("Root endpoint called", extra={"service": SERVICE_NAME})
    
    # Simulate random errors
    if random.random() < ERROR_RATE:
        logger.error("Random error simulated", extra={"service": SERVICE_NAME})
        raise Exception("Random error simulated")

    if TARGET_SERVICE_URL:
        with trace.get_tracer(__name__).start_as_current_span("call_target_service"):
            logger.info(f"Calling target service: {TARGET_SERVICE_URL}", extra={"service": SERVICE_NAME})
            try:
                resp = requests.get(TARGET_SERVICE_URL)
                return {"Hello": "World", "From": SERVICE_NAME, "TargetResponse": resp.json()}
            except Exception as e:
                logger.error(f"Failed to call target service: {e}", extra={"service": SERVICE_NAME})
                return {"Hello": "World", "From": SERVICE_NAME, "Error": str(e)}
    
    # Simulate some work
    time.sleep(random.uniform(0.1, 0.5))
    return {"Hello": "World", "From": SERVICE_NAME}

@app.get("/error")
def trigger_error():
    logger.error("Error endpoint triggered", extra={"service": SERVICE_NAME})
    raise Exception("This is a simulated error")
