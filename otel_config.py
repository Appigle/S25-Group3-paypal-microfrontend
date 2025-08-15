import os
import logging
from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor
from opentelemetry.semconv.resource import ResourceAttributes


def setup_opentelemetry(app, service_name="paypal-microfrontend"):
    """
    Configure OpenTelemetry for the FastAPI application
    """
    # Get configuration from environment variables
    otlp_endpoint = os.getenv("OTLP_ENDPOINT", "https://otel.xiaopotato.top")
    environment = os.getenv("ENVIRONMENT", "development")

    # Create resource with service information
    resource = Resource.create({
        ResourceAttributes.SERVICE_NAME: service_name,
        ResourceAttributes.SERVICE_VERSION: "1.0.0",
        ResourceAttributes.DEPLOYMENT_ENVIRONMENT: environment,
        ResourceAttributes.TELEMETRY_SDK_NAME: "opentelemetry",
        ResourceAttributes.TELEMETRY_SDK_VERSION: "1.0.0",
    })

    # Configure tracing
    trace_provider = TracerProvider(resource=resource)
    trace_processor = BatchSpanProcessor(
        OTLPSpanExporter(endpoint=f"{otlp_endpoint}/v1/traces")
    )
    trace_provider.add_span_processor(trace_processor)
    trace.set_tracer_provider(trace_provider)

    # Configure metrics
    metric_reader = PeriodicExportingMetricReader(
        OTLPMetricExporter(endpoint=f"{otlp_endpoint}/v1/metrics"),
        export_interval_millis=5000  # Export every 5 seconds
    )
    metric_provider = MeterProvider(
        resource=resource, metric_readers=[metric_reader])
    metrics.set_meter_provider(metric_provider)

    # Get tracer and meter instances
    tracer = trace.get_tracer(__name__)
    meter = metrics.get_meter(__name__)

    # Create custom metrics
    request_counter = meter.create_counter(
        name="http_requests_total",
        description="Total number of HTTP requests",
        unit="1"
    )

    request_duration = meter.create_histogram(
        name="http_request_duration_seconds",
        description="HTTP request duration in seconds",
        unit="s"
    )

    # Instrument FastAPI
    FastAPIInstrumentor.instrument_app(
        app,
        tracer_provider=trace_provider,
        meter_provider=metric_provider,
        request_hook=lambda span, request: span.set_attribute(
            "custom.request_id", request.headers.get("X-Request-ID", "unknown")),
        response_hook=lambda span, response: span.set_attribute(
            "custom.response_status", response.status_code)
    )

    # Instrument logging
    LoggingInstrumentor().instrument(
        set_logging_format=True,
        log_level=logging.INFO
    )

    return tracer, meter, request_counter, request_duration


def create_custom_span(tracer, operation_name, attributes=None):
    """
    Helper function to create custom spans
    """
    with tracer.start_as_current_span(operation_name, attributes=attributes or {}) as span:
        return span


def log_paypal_operation(tracer, operation, status, details=None):
    """
    Helper function to log PayPal operations with tracing
    """
    with tracer.start_as_current_span(f"paypal.{operation}") as span:
        span.set_attribute("paypal.operation", operation)
        span.set_attribute("paypal.status", status)
        if details:
            span.set_attribute("paypal.details", str(details))
        return span
